# Практическая работа № 3

Контейнер калькулятора подключается к общему Kafka `kafka:9092` в сети `kafkanet` и к MariaDB в сети `luginin-pr2_default`. Он использует отдельную базу `myWebCalculatorDb` и отдельный топик `luginin-433901-pr3-calculations`. Kafka, Kafka UI и MariaDB должны быть запущены до развёртывания.

Укажите в локальном `.env` пароль пользователя `luginin_pr3` в переменной `CALCULATOR_DB_PASSWORD`. При старте приложение применяет миграции. По умолчанию Compose не публикует порты. Для демонстрации на выделенном порту 5067 используйте второй файл:

```sh
docker compose -p luginin-pr3 build web
docker compose -p luginin-pr3 -f docker-compose.yml -f docker-compose.publish.yml up -d --no-build
```

Контроллер отправляет событие в Kafka и показывает его идентификатор. Фоновый обработчик подтверждает смещение после записи в MariaDB. Уникальный индекс по идентификатору события предотвращает дубликат при повторной доставке.
