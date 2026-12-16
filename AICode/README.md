[Документация](../docs/README.md) / Распознавание

# Проверка детектора на фотографии

В [Data](Data/) лежат 19 кадров. Для быстрой проверки возьмите один снимок и модель, которой размечена демонстрационная карта. Откройте [окружение станции](../ground_station/README.md) и выполните из корня проекта

```bash
python -m pip install openvino
python - <<'PY'
from pathlib import Path
from ultralytics import YOLO

photo = sorted(Path("AICode/Data").glob("*.jpg"))[0]
model = YOLO("AICode/team_best_4class_openvino_model", task="detect")
result = model.predict(source=str(photo), device="cpu", conf=0.25)[0]
Path("AICode/overlays").mkdir(exist_ok=True)
result.save(filename="AICode/overlays/example.jpg")
print(photo.name, len(result.boxes))
PY
```

Откройте `AICode/overlays/example.jpg` и сравните рамки с исходным фото. Порог 0,25 выбран для примера. При нуле рамок проверьте, есть ли на фото предметы нужных классов.

## Выбор модели

| Модель | Что распознаёт |
| --- | --- |
| [team_best_4class](team_best_4class_openvino_model/metadata.yaml) | Металл, прочие предметы, бумага, пластик |
| [best_int8](best_int8_openvino_model/metadata.yaml) | Мусор, бумага, банка, ноги |
| [yolo26x](yolo26x_int8_openvino_model/metadata.yaml) | Общие категории объектов из списка names |

Номер класса зависит от модели. Например, индекс 2 у первой означает бумагу, а у второй банку. Сохраняйте название модели вместе с результатом. [Пакетный пример](test.py) рассчитан на Intel NPU и запускается из каталога AICode.

## Оценка качества

Для проверки на новых данных отделите целые записи от обучающей выборки. Посчитайте пропуски и ложные отметки отдельно для каждой камеры. Кадры из одного видео часто почти одинаковы, поэтому случайное разбиение по кадрам может завысить результат.

[Эксперименты Atlas и ограничения выборки](../offline_lab/README.md) · [Код детектора](../ground_station/vision/litter.py)

## Лицензии моделей

Четыре контрольные точки Ultralytics в формате PT содержат метку [AGPL-3.0](https://www.gnu.org/licenses/agpl-3.0.html). Условия MIT в корне не заменяют лицензии сторонних компонентов. Список файлов и контрольные суммы приведены в [weights.sha256](../offline_lab/weights.sha256).
