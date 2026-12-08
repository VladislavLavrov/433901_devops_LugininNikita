using Calculator.Messaging;
using Confluent.Kafka;
using Microsoft.AspNetCore.Mvc;

namespace Calculator.Controllers
{
    public class CalculatorController : Controller
    {
        private readonly CalculationProducer _producer;
        private readonly ILogger<CalculatorController> _logger;

        public CalculatorController(
            CalculationProducer producer,
            ILogger<CalculatorController> logger)
        {
            _producer = producer;
            _logger = logger;
        }

        [HttpGet]
        public IActionResult Index()
        {
            return View();
        }

        [HttpPost]
        [ValidateAntiForgeryToken]
        public async Task<IActionResult> Calculate(
            double num1,
            double num2,
            string operation,
            CancellationToken cancellationToken)
        {
            ViewBag.Num1 = num1;
            ViewBag.Num2 = num2;
            ViewBag.Operation = operation;

            if (!ModelState.IsValid || !double.IsFinite(num1) || !double.IsFinite(num2))
            {
                ViewBag.Error = "Введите два конечных числа.";
                return View("Index");
            }

            double result;

            switch (operation)
            {
                case "add":
                    result = num1 + num2;
                    break;

                case "subtract":
                    result = num1 - num2;
                    break;

                case "multiply":
                    result = num1 * num2;
                    break;

                case "divide":
                    if (num2 == 0)
                    {
                        ViewBag.Error = "Деление на ноль невозможно.";
                        return View("Index");
                    }

                    result = num1 / num2;
                    break;

                case "remainder":
                    if (num2 == 0)
                    {
                        ViewBag.Error = "Нельзя вычислить остаток от деления на ноль.";
                        return View("Index");
                    }

                    result = num1 % num2;
                    break;

                case "power":
                    result = Math.Pow(num1, num2);
                    break;

                default:
                    ViewBag.Error = "Неизвестная операция.";
                    return View("Index");
            }

            if (!double.IsFinite(result))
            {
                ViewBag.Error = "Результат выходит за допустимый диапазон.";
                return View("Index");
            }

            var calculation = new CalculationEvent(
                Guid.NewGuid(), num1, num2, operation, result, DateTime.UtcNow);
            try
            {
                await _producer.PublishAsync(calculation, cancellationToken);
            }
            catch (KafkaException exception)
            {
                _logger.LogWarning(exception, "Не подтверждена публикация расчёта {EventId}.", calculation.EventId);
                Response.StatusCode = StatusCodes.Status503ServiceUnavailable;
                ViewBag.Error = "Kafka не подтвердила отправку расчёта.";
                return View("Index");
            }

            ViewBag.Result = result;
            ViewBag.EventId = calculation.EventId;

            return View("Index");
        }
    }
}
