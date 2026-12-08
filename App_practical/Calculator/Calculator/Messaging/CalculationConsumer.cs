using System.Text.Json;
using Calculator.Data;
using Confluent.Kafka;
using Microsoft.EntityFrameworkCore;

namespace Calculator.Messaging;

public sealed class CalculationConsumer(
    KafkaSettings settings,
    IServiceScopeFactory scopes,
    ILogger<CalculationConsumer> logger) : BackgroundService
{
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        await Task.Yield();

        while (!stoppingToken.IsCancellationRequested)
        {
            try
            {
                await ConsumeAsync(stoppingToken);
            }
            catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
            {
                break;
            }
            catch (Exception exception) when (!stoppingToken.IsCancellationRequested)
            {
                logger.LogWarning(exception, "Ошибка обработки сообщения Kafka. Повтор через 3 секунды.");
                await Task.Delay(TimeSpan.FromSeconds(3), stoppingToken);
            }
        }
    }

    private async Task ConsumeAsync(CancellationToken cancellationToken)
    {
        using var consumer = new ConsumerBuilder<string, string>(new ConsumerConfig
        {
            BootstrapServers = settings.BootstrapServers,
            GroupId = settings.ConsumerGroup,
            AutoOffsetReset = AutoOffsetReset.Earliest,
            EnableAutoCommit = false,
            AllowAutoCreateTopics = false
        }).Build();

        consumer.Subscribe(settings.Topic);
        try
        {
            while (!cancellationToken.IsCancellationRequested)
            {
                var message = consumer.Consume(cancellationToken);
                var calculation = ReadCalculation(message);
                if (calculation is not null)
                {
                    await using var scope = scopes.CreateAsyncScope();
                    var db = scope.ServiceProvider.GetRequiredService<CalculatorDbContext>();
                    // Re-delivery after a failed offset commit must not duplicate a row.
                    await db.Database.ExecuteSqlInterpolatedAsync($"""
                        INSERT INTO Calculations
                            (KafkaEventId, FirstNumber, SecondNumber, Operation, Result, CreatedAt)
                        VALUES
                            ({calculation.EventId}, {calculation.FirstNumber}, {calculation.SecondNumber},
                             {calculation.Operation}, {calculation.Result}, {calculation.CreatedAt})
                        ON DUPLICATE KEY UPDATE KafkaEventId = KafkaEventId
                        """, cancellationToken);
                    logger.LogInformation("Расчёт {EventId} сохранён. Kafka offset {Offset}.",
                        calculation.EventId, message.Offset.Value);
                }

                consumer.Commit(message);
            }
        }
        finally
        {
            consumer.Close();
        }
    }

    private CalculationEvent? ReadCalculation(ConsumeResult<string, string> message)
    {
        try
        {
            var payload = message.Message.Value;
            var calculation = payload is null ? null : JsonSerializer.Deserialize<CalculationEvent>(payload);
            if (calculation is not null && calculation.IsValid() &&
                string.Equals(message.Message.Key, calculation.EventId.ToString("D"), StringComparison.Ordinal))
            {
                return calculation;
            }
        }
        catch (JsonException)
        {
            // A malformed record cannot succeed on retry.
        }

        logger.LogWarning("Пропущено некорректное событие Kafka {Offset}.", message.TopicPartitionOffset);
        return null;
    }
}
