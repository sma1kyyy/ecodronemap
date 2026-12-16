# EcoDroneMap

[![Геоскан Пионер Мини 2](docs/badges/geoscan.svg)](pioneer_kit/README.md)
[![Ultralytics YOLO26](docs/badges/yolo.svg)](AICode/README.md)

**Карта мусора по видеозаписи с дрона.** EcoDroneMap собирает снимки площадки в мозаику и отмечает на ней возможные находки. Выберите точку, чтобы увидеть предмет на нескольких кадрах и решить, стоит ли включать его в отчёт.

**[Открыть демо](https://ecodronemap.ru/)** · [Разобрать запись в Atlas](https://ecodronemap.ru/atlas) · [Посмотреть площадку в 3D](https://ecodronemap.ru/3d?run=team_full_cage_2026) · [Документация](docs/README.md)

[![Atlas 4. Слева карта с семью отметками, справа кадры нижней камеры с выбранной банкой](docs/images/atlas.png)](https://ecodronemap.ru/atlas)

## Что попадает на карту

На этой записи модель выделила семь объектов. Шесть находятся внутри участка. Отметка № 4 лежит за границей, поэтому в выгрузку она не попадёт.

Попробуйте в [Atlas](https://ecodronemap.ru/atlas) выбрать **№ 1**. Модель распознала банку с уверенностью 92 %. Сравните кадры и нажмите «Подтвердить», если согласны. Кнопка «Скачать CSV» сохранит таблицу с координатами на снимке и номерами кадров.

[Как проверить спорную находку](docs/ATLAS.md) · [Как перенести точки на географическую карту](docs/MAPS.md)

## С чего начать

| Задача | Где открыть |
| --- | --- |
| Показать проект с телефона | [Мобильная версия](https://ecodronemap.ru/mobile) |
| Посмотреть, как строится маршрут | [Симулятор в браузере](https://ecodronemap.ru/assets/explore/) |
| Запустить интерфейс с двумя камерами | [Наземная станция в режиме симуляции](ground_station/README.md) |
| Проверить модель на фотографии | [Пример для CPU](AICode/README.md) |
| Обработать собственные видео | [Установка и запуск Atlas 4](offline_lab/README.md) |

### Демо на своём компьютере

Понадобятся Git и Python 3. Для просмотра архива скачивать веса моделей отдельно не нужно.

```bash
git clone https://github.com/sma1kyyy/ecodronemap.git
cd ecodronemap
python3 -m http.server 8080 --bind 127.0.0.1 --directory demo_site
```

Откройте [сайт](http://127.0.0.1:8080/) или [отчёт Atlas](http://127.0.0.1:8080/atlas.html). Для остановки сервера нажмите Ctrl+C.

## Как это работает

[![Python](docs/badges/python.svg)](ground_station/README.md)
[![OpenCV](docs/badges/opencv.svg)](offline_lab/README.md)
[![OpenVINO](docs/badges/openvino.svg)](AICode/README.md)
[![Three.js](docs/badges/three.svg)](docs/MAPS.md)
[![Cloudflare](docs/badges/cloudflare.svg)](demo_site/README.md)

Передняя камера показывает обстановку по ходу движения. Нижняя снимает поверхность для карты. При обработке записей Atlas сопоставляет кадры, объединяет наблюдения одного предмета и сохраняет их для проверки. В публичном отчёте доступны фрагменты нижней камеры.

Публичный сайт работает с архивом и симулятором. Автономный облёт открытой местности, обход реальных препятствий и возврат на старт ещё требуют полевых испытаний.

[Архитектура](docs/ARCHITECTURE.md) · [Бортовое ПО](pioneer_kit/README.md) · [Тесты](tests/README.md) · [Презентация](docs/presentation.pptx) · [Telegram](https://t.me/sma1kyyy)

[![Лицензия MIT](docs/badges/license.svg)](LICENSE)

[Результаты испытаний и ограничения](docs/VALIDATION.md) · [Привязка CSV к WGS 84](docs/MAPS.md)
