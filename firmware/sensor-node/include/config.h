#pragma once

#include <Arduino.h>

constexpr const char *FIRMWARE_VERSION = "0.1.0";

// Pin (ESP32 DevKit). GPIO 34 dan 35 termasuk ADC1, sehingga tetap berfungsi saat Wi-Fi menyala.
constexpr uint8_t PIN_TEMPERATURE = 32;  // DS18B20
constexpr uint8_t PIN_PH = 34;           // PH-4502C
constexpr uint8_t PIN_TDS = 35;          // TDS Meter V1.0
constexpr uint8_t PIN_I2C_SDA = 21;      // LCD 16x2 dengan modul I2C
constexpr uint8_t PIN_I2C_SCL = 22;

// Pewaktuan
constexpr uint32_t POST_INTERVAL_MS = 5000;
constexpr uint32_t WIFI_CONNECT_TIMEOUT_MS = 15000;
constexpr uint16_t HTTP_TIMEOUT_MS = 5000;
constexpr uint16_t LOOP_DELAY_MS = 200;

// ADC (12 bit, 0-3,3 V). Kalibrasi di bawah diukur dengan cara baca ini:
// median dari ADC_SAMPLES pembacaan, lalu rata-rata bergerak eksponensial (EMA) pada tegangan.
constexpr float ADC_VREF = 3.30f;
constexpr float ADC_MAX = 4095.0f;
constexpr uint8_t ADC_SAMPLES = 50;  // harus genap (median diambil dari dua nilai tengah)
constexpr uint8_t ADC_SAMPLE_INTERVAL_MS = 2;
constexpr float EMA_ALPHA = 0.25f;  // bobot pembacaan terbaru, berlaku untuk tegangan pH dan TDS

// pH: kalibrasi dua segmen dengan buffer 4,01; 6,86; dan 9,18.
// Tegangan diperbarui 2 Des 2026 dari kalibrasi tim di Arduino IDE (median 50 pembacaan).
// Kalibrasi hanya berlaku untuk satu probe dan satu modul: ulangi bila salah satunya diganti.
constexpr float PH_BUFFER_ACID = 4.01f;
constexpr float PH_BUFFER_NEUTRAL = 6.86f;
constexpr float PH_BUFFER_BASE = 9.18f;
constexpr float PH_VOLTS_ACID = 3.1387f;
constexpr float PH_VOLTS_NEUTRAL = 2.4585f;
constexpr float PH_VOLTS_BASE = 2.0560f;

// TDS: kValue dari kalibrasi tim di Arduino IDE terhadap TDS meter acuan
// (skala 0,5). EC (mS/cm) = ppm / 500.
constexpr float TDS_K_VALUE = 1.7189f;
constexpr float TDS_AIR_VOLTS = 0.05f;  // di bawah nilai ini probe dianggap berada di udara
constexpr float TDS_PPM_PER_MS_CM = 500.0f;
constexpr float TEMPERATURE_COEFFICIENT = 0.02f;
constexpr float REFERENCE_TEMPERATURE = 25.0f;