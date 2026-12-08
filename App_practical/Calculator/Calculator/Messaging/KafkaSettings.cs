namespace Calculator.Messaging;

public sealed class KafkaSettings
{
    public required string BootstrapServers { get; init; }
    public required string Topic { get; init; }
    public required string ConsumerGroup { get; init; }
}
