namespace Calculator.Messaging;

public sealed record CalculationEvent(
    Guid EventId,
    double FirstNumber,
    double SecondNumber,
    string Operation,
    double Result,
    DateTime CreatedAt)
{
    public bool IsValid() =>
        EventId != Guid.Empty &&
        double.IsFinite(FirstNumber) &&
        double.IsFinite(SecondNumber) &&
        double.IsFinite(Result) &&
        Operation is "add" or "subtract" or "multiply" or "divide" or "remainder" or "power" &&
        ((Operation is not "divide" and not "remainder") || SecondNumber != 0);
}
