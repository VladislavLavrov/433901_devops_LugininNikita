using System.Text.Json;
using Confluent.Kafka;

namespace Calculator.Messaging;

public sealed class CalculationProducer : IDisposable
{
    private readonly KafkaSettings _settings;
    private readonly IProducer<string, string> _producer;

    public CalculationProducer(KafkaSettings settings)
    {
        _settings = settings;
        _producer = new ProducerBuilder<string, string>(new ProducerConfig
        {
            BootstrapServers = settings.BootstrapServers,
            EnableIdempotence = true,
            AllowAutoCreateTopics = false,
            MessageTimeoutMs = 5000
        }).Build();
    }

    public async Task PublishAsync(CalculationEvent calculation, CancellationToken cancellationToken)
    {
        await _producer.ProduceAsync(_settings.Topic, new Message<string, string>
        {
            Key = calculation.EventId.ToString("D"),
            Value = JsonSerializer.Serialize(calculation)
        }, cancellationToken);
    }

    public void Dispose() => _producer.Dispose();
}
