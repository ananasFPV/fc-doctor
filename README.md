# FC Doctor

Кишеньковий діагност і прошивальник польотних контролерів FPV-дронів. Замінює ноутбук у полі: підключи USB, натисни TEST, і за 10 секунд побачиш, чи готовий дрон до польоту і що з ним не так.

**MVP:** готова плата Espressif ESP32-S3-USB-OTG у друкованому корпусі ≈100×35×17 мм, бюджет ≈ $191 (3 прототипи). Модель `cad/fc_doctor_v2.py`, рендери `renders/v2_*.png`, STEP/STL у `cad/out_v2/`.

| MVP у зборі | Рознесений вигляд |
|---|---|
| ![v2](renders/v2_01_assembled.png) | ![v2x](renders/v2_02_exploded.png) |

### Серійна версія з власною платою (після MVP)
Модель `cad/fc_doctor.py`, файли `stl/`, `step/`, компоненти в `docs/bom_v1_custom_pcb.md`.

| Зібраний вигляд | Рознесений вигляд | Розріз |
|---|---|---|
| ![front](renders/assembled_front.png) | ![exploded](renders/exploded.png) | ![section](renders/section.png) |

## Що вміє
- Вердикт «готовий / не готовий» з причинами українською (через MSP і CLI Betaflight).
- Шум гіроскопа, сигнал приймача, тест моторів по черзі (без пропелерів).
- Захист від КЗ і вимір струму плати по USB.
- Автобекап налаштувань (`diff all`) кожного дрона на microSD, відновлення однією кнопкою.
- Прошивка Betaflight через USB DFU з бібліотеки на картці; прошивка й прив'язка ELRS через UART-кабель.

## Структура
| Папка | Вміст |
|---|---|
| `cad/` | Параметричні моделі CadQuery: MVP `fc_doctor_v2.py` (вихід у `cad/out_v2/`) і серійна `fc_doctor.py`; рендер `render.py`, перевірка колізій `check.py` |
| `cad/out_v2/` | STEP і STL корпусу MVP |
| `stl/` | Деталі серійної версії для друку та компоненти для візуалізації |
| `step/` | STEP серійної версії та збірка `fc_doctor_assembly.step` |
| `renders/` | PNG-рендери і GIF-анімація складання |
| `firmware/` | ESP-IDF проєкт: протокол MSP v1/v2, аналіз `status`, бекап/відновлення, тести |
| `docs/` | Опис для заявки, BOM і бюджет, пітч, апаратна частина |

## Як зібрати модель
```bash
pip install cadquery pyvista imageio
cd cad
python3 fc_doctor_v2.py         # MVP: STEP + STL у out_v2
python3 fc_doctor.py            # серійна версія: STEP + STL
python3 check.py                # перевірка колізій
xvfb-run -a python3 render.py   # рендери
```

## Тести прошивки (на ПК)
```bash
cd firmware/test && make
```
