# RoboDesk Hardware & Wiring Specification

## 1. System Overview & Core Controller

The hardware architecture is driven by an **18-pin ESP32-S3 SuperMini** development board (**ESP32-S3FH4R2** SoC) running dual-core FreeRTOS firmware. The board coordinates peripheral rendering via I2C and bidirectional digital audio streaming across dual dedicated I2S buses, with native USB Type-C support.

### Core Peripherals

* **Microcontroller:** ESP32-S3 SuperMini (`ESP32-S3FH4R2`, Dual-Core Xtensa® LX7 @ 240 MHz, 4 MB QSPI Flash, 2 MB QSPI PSRAM, 512 KB SRAM, Native USB-C)
* **Display:** 0.96-inch SSD1306 monochrome OLED (128x64 pixels, I2C address `0x3C`)
* **Microphone (Audio In):** INMP441 Omnidirectional MEMS microphone (Digital I2S, Port 0 RX)
* **Audio Out (DAC/Amp):** MAX98357A Mono Class-D amplifier module (Digital I2S, Port 1 TX)
* **Speaker:** 4Ω to 8Ω, 2W–3W micro dynamic speaker unit
* **Touch Sensor:** TTP223 capacitive touch module (3.3V digital output on `GPIO 1`)

---

## 2. ESP32-S3 SuperMini Pinout & Pin Selection Rationale

The ESP32-S3 SuperMini breaks out **18 breadboard-friendly 2.54 mm edge pins** (two rows of 9 pins) plus **20 underside solder pads**. All RoboDesk peripherals are mapped strictly to the **18 side header pins** so no fine-pitch underside soldering is required.

### 2.1 Edge Header Layout (18 Pins)

> ⚠️ **Verify Silkscreen Labels on Your Board:** Third-party ESP32-S3 SuperMini clones (e.g., Nologo, Tenstar, generic batches) can vary slightly in top/bottom silkscreen orientation or which side `GPIO 7` sits on. **Always match the exact pin label printed on your PCB (`5V`, `GND`, `3V3`, `4`, `5`, `6`, `8`, `9`, `11`, `12`, `13`) rather than counting header positions blindly.**

Typical orientation viewed from the top (USB-C port at the top, ceramic antenna at the bottom):

```text
                ┌───────[ USB-C ]───────┐
           5V ──┤ 1                  18 ├── TX (GPIO 43)
          GND ──┤ 2                  17 ├── RX (GPIO 44)
          3V3 ──┤ 3     ESP32-S3     16 ├── GPIO 13 [Mic SD]
       GPIO 1 ──┤ 4     SuperMini    15 ├── GPIO 12 [Mic SCK]
       GPIO 2 ──┤ 5    (22.5×18mm)   14 ├── GPIO 11 [Mic WS]
      GPIO 3* ──┤ 6                  13 ├── GPIO 10 (Free / Spacer)
 [Amp LRC]  4 ──┤ 7                  12 ├── GPIO 9  [OLED SCL]
 [Amp BCLK] 5 ──┤ 8                  11 ├── GPIO 8  [OLED SDA]
 [Amp DIN]  6 ──┤ 9                  10 ├── GPIO 7  (Free)
                └───────────────────────┘
```

### 2.2 Reserved, Restricted & Free Pins

* **Avoided / Reserved Pins:**
  * **`GPIO 0`** *(underside pad / `BOOT` button)*: Boot mode strapping pin (`LOW` at reset enters download mode).
  * **`GPIO 3`** *(side header)*: ESP32-S3 JTAG strapping pin; also wired to an internal `VBUS` resistive voltage divider on many S3 SuperMini revisions. Kept unused.
  * **`GPIO 19` / `GPIO 20`** *(internal)*: Native USB-C `D-` / `D+` lines. Reserved for USB CDC / JTAG flashing and serial console.
  * **`GPIO 26`–`GPIO 37`** *(internal)*: Connected internally to embedded 4 MB Flash and 2 MB QSPI PSRAM. Never use.
  * **`GPIO 43` (`TX`) / `GPIO 44` (`RX`)** *(side header)*: Default UART0 / ROM boot console pins. Kept free to avoid boot-time pull-up/log interference.
  * **`GPIO 45` / `GPIO 46`** *(underside pads)*: Boot strapping pins (`VDD_SPI`, ROM logging). Avoid.
  * **`GPIO 48`** *(underside pad)*: Connected to the onboard WS2812 RGB NeoPixel LED.
* **Clean Free Expansion Pins on Side Header:**
  * **`GPIO 2`**, **`GPIO 7`**, and **`GPIO 10`** remain completely free on the 2.54 mm header. All three belong to **`ADC1`** (safe for analog reads even with Wi-Fi active) and support capacitive touch and digital I/O (e.g., for HC-SR04 ultrasonic trigger/echo). **`GPIO 1`** is assigned to the capacitive touch sensor (`PIN_TOUCH`).

---

## 3. Complete Master Wiring Matrix

The wiring layout keeps **I2S1 TX (5V Speaker Amplifier)** on `GPIO 4–6` alongside the `5V`/`GND` power pins, and routes **I2C (OLED)** on ESP32-S3's native default `GPIO 8–9` plus **I2S0 RX (Microphone)** on `GPIO 11–13`, with `GPIO 10` acting as a physical isolation spacer between I2C and I2S0.

> **Logic Voltage Warning:** Every ESP32-S3 GPIO operates strictly at **3.3V logic** and is **NOT 5V-tolerant**. Never connect 5V to the SSD1306 OLED, INMP441 microphone, or any GPIO pin.

| Module | Pin Label | ESP32-S3 GPIO / Pin | Electrical Net / Signal | Voltage / Level | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SSD1306 OLED** | VCC | **3V3** | Power (3.3V Rail) | 3.3V DC | Connect strictly to `3V3` (never `5V`) |
| | GND | **GND** | Ground | 0V | Common system ground |
| | SDA | **GPIO 8** | I2C Data (SDA) | 3.3V Logic | Native ESP32-S3 default `SDA`; module has pull-ups |
| | SCL | **GPIO 9** | I2C Clock (SCL) | 3.3V Logic | Native ESP32-S3 default `SCL`; clocked at 400 kHz (`Wire.setClock`) |
| **INMP441 Mic** | VDD | **3V3** | Power (3.3V Rail) | 3.3V DC | Requires clean, decoupled 3.3V (max 3.6V) |
| | GND | **GND** | Ground | 0V | Common system ground |
| | L/R | **GND** | Channel Select | 0V | Pull to `GND` for Left Channel select |
| | WS | **GPIO 11** | I2S0 Word Select (WS/LRCK) | 3.3V Logic | Frame clock (16 kHz) |
| | SCK | **GPIO 12** | I2S0 Continuous Clock (SCK/BCLK) | 3.3V Logic | Bit clock line |
| | SD | **GPIO 13** | I2S0 Serial Data (SD) | 3.3V Logic | Serial PCM audio input to ESP32-S3 |
| **MAX98357A Amp** | VIN | **5V** | Power (USB 5V / VBUS Rail) | 5.0V DC | Connect strictly to `5V` (never overload the 3.3V LDO) |
| | GND | **GND** | Ground | 0V | Common system ground |
| | LRC | **GPIO 4** | I2S1 Word Select (LRC/WS) | 3.3V Logic | Left/Right frame clock |
| | BCLK | **GPIO 5** | I2S1 Bit Clock (BCLK) | 3.3V Logic | Bit clock line |
| | DIN | **GPIO 6** | I2S1 Serial Data (DIN) | 3.3V Logic | Audio PCM data stream from ESP32-S3 |
| | GAIN | **GND / NC** | Gain Setting | — | Leave floating for 9 dB; tie to `GND` for 12 dB |
| | SD_MODE | **Unconnected** | Mode / Shutdown | — | Leave unconnected for `(L + R) / 2` mix |
| **Speaker** | + | **OUT+** | Balanced Audio Output | Differential | Connect directly to speaker positive terminal |
| | - | **OUT-** | Balanced Audio Output | Differential | Never connect `OUT-` to `GND` or chassis |
| **TTP223 Touch** | VCC | **3V3** | Power (3.3V Rail) | 3.3V DC | Connect to `3V3` (adjacent to `GND` and `GPIO 1`) |
| | GND | **GND** | Ground | 0V | Common system ground |
| | I/O (SIG) | **GPIO 1** | Digital Touch Input | 3.3V Logic | Active `HIGH` on touch (configured with `INPUT_PULLDOWN`) |

---

## 4. Subsystem Hookup Details

### 4.1 Display Interface (SSD1306 I2C)

* **Bus:** Hardware I2C configured on ESP32-S3 native default pins (`SDA = GPIO 8`, `SCL = GPIO 9`).
* **Power Supply:** Connect `VCC` to the `3V3` pin.
* **Pull-up Resistors:** Most SSD1306 breakout boards include onboard 4.7 kΩ pull-ups to `VCC` (3.3V). External pull-ups are not required unless using long jumper wires (> 15 cm).

```text
  ESP32-S3 SuperMini                  SSD1306 OLED
  ┌─────────────────┐               ┌───────────────┐
  │            3V3  ├───────────────┤ VCC           │
  │            GND  ├───────────────┤ GND           │
  │          GPIO8  ├───────────────┤ SDA           │
  │          GPIO9  ├───────────────┤ SCL           │
  └─────────────────┘               └───────────────┘
```

---

### 4.2 Microphone Interface (INMP441 I2S0 RX)

* **Bus:** Dedicated I2S Controller 0 configured in Master Receive mode (`I2S_NUM_0`).
* **Channel Configuration:** `L/R` pin must be wired to **GND** to assign the microphone to the Left channel, matching the firmware driver format `I2S_CHANNEL_FMT_ONLY_LEFT`.
* **Voltage Rating:** Absolute maximum $V_{DD}$ is 3.6V. Never wire `VDD` to `5V`.
* **Note on `GPIO 11–13`:** On ESP32-S3, `GPIO 11–13` map to `ADC2` (which shares hardware with Wi-Fi for analog reads), making them ideal for digital I2S signals while leaving `ADC1` pins (`GPIO 1, 2, 7, 10`) available for analog sensors.

```text
  ESP32-S3 SuperMini                   INMP441 MEMS
  ┌─────────────────┐               ┌───────────────┐
  │            3V3  ├───────────────┤ VDD           │
  │            GND  ├───┬───────────┤ GND           │
  │                 │   └───────────┤ L/R (Left Ch) │
  │         GPIO11  ├───────────────┤ WS            │
  │         GPIO12  ├───────────────┤ SCK           │
  │         GPIO13  ├───────────────┤ SD            │
  └─────────────────┘               └───────────────┘
```

---

### 4.3 Audio Amplifier Interface (MAX98357A I2S1 TX)

* **Bus:** Dedicated I2S Controller 1 configured in Master Transmit mode (`I2S_NUM_1`).
* **Power Supply:** Connect `VIN` to the ESP32-S3 SuperMini **`5V`** pin (direct USB VBUS power). Driving the amplifier from `3V3` will overload the SuperMini's small 500 mA LDO, causing brownouts and severe audio clipping.
* **Speaker Terminals:** The outputs (`+` and `-`) form a filterless Class-D bridge-tied load (BTL). **Never tie either speaker terminal to ground or to each other.**

```text
  ESP32-S3 SuperMini                  MAX98357A DAC/AMP
  ┌─────────────────┐               ┌─────────────────┐
  │            5V   ├───────────────┤ VIN             │       ┌─────────┐
  │            GND  ├───────────────┤ GND        OUT+ ├───────┤ Speaker │
  │          GPIO4  ├───────────────┤ LRC        OUT- ├───────┤ 4Ω / 3W │
  │          GPIO5  ├───────────────┤ BCLK            │       └─────────┘
  │          GPIO6  ├───────────────┤ DIN             │
  └─────────────────┘               └─────────────────┘
```

---

## 5. Power Architecture & Electrical Protection

```text
  5V USB-C Input (VBUS)
       │
       ├───> [ SuperMini 5V ] ──> [ ME6211 3.3V LDO (~500mA) ] ──┬──> ESP32-S3 + Wi-Fi
       │                                                         ├──> SSD1306 OLED (~25mA)
       │                                                         └──> INMP441 Mic (~1.5mA)
       │
       └───> [ MAX98357A VIN ] ──> Class-D Stage ───────────────────> Speaker (+/-)
                 ▲
          [100µF–470µF Cap]
```

### 5.1 LDO Thermal Budget, Transient Current & Brownout Prevention

* **Onboard 3.3V Regulator:** Unlike larger DevKit modules with an 800 mA–1 A AMS1117, the ESP32-S3 SuperMini uses a compact **ME6211 (or equivalent) 500 mA ultra-low-dropout regulator**. Keep only low-current 3.3V logic loads (SSD1306 OLED + INMP441 mic, ~30 mA combined) on `3V3`.
* **Current Spikes:** When Wi-Fi transmission bursts (~300–350 mA peaks) coincide with high speaker output, combined 5V transient current draw can exceed 600 mA – 900 mA.
* **Firmware Mitigation:** The firmware disables the hardware brownout detector in `setup()` via `WRITE_PERI_REG(RTC_CNTL_BROWN_OUT_REG, 0)`.
* **Hardware Decoupling:** Place an electrolytic capacitor (**100 µF to 470 µF**, 10V or higher) directly across `5V` (`VIN`) and `GND` near the MAX98357A module to absorb Class-D speaker current spikes. Adding a 10 µF – 100 µF capacitor across `3V3` and `GND` further stabilizes the ESP32-S3 during Wi-Fi bursts.
* **Host USB Supply:** Power the assembly via a direct USB 3.0 port (900 mA capability) or an external 5V 2A USB wall adapter using a good-quality USB-C cable. Avoid unpowered USB 2.0 hubs.

### 5.2 Noise Isolation & Grounding

* **Common Ground:** Maintain a single solid common ground reference between all modules.
* **I2S Crosstalk:** Separating **I2S1 TX (`GPIO 4, 5, 6`)** and **I2S0 RX (`GPIO 11, 12, 13`)** onto opposite edges of the SuperMini reduces clock-line coupling. Keep all I2S jumper wires under 12 cm to minimize ringing and high-frequency interference on the microphone input.
* **Acoustic Separation:** Isolate the INMP441 microphone physically from the speaker housing using soft silicone, foam, or gasket material to reduce chassis vibration transmission.

---

## 6. Pre-Power Verification Checklist

1. **Polarity & Rail Separation Check:** Confirm that `5V` (`VBUS`) and `3V3` nets are nowhere cross-connected. Connecting `5V` to the INMP441, SSD1306, or any ESP32-S3 GPIO will permanently damage the components.
2. **PCB Silkscreen Verification:** Confirm wires connect to the exact printed GPIO labels (`4`, `5`, `6`, `8`, `9`, `11`, `12`, `13`) on your specific ESP32-S3 SuperMini board and that `GPIO 3`, `GPIO 43 (TX)`, and `GPIO 44 (RX)` are left unconnected.
3. **Channel Pull-Down:** Verify that pin `L/R` of the INMP441 is tied directly to `GND`.
4. **Floating Speaker Output:** Ensure the speaker terminals are isolated from the chassis and do not touch any system ground net.
5. **I2C Pull-Up Voltage:** Confirm that the OLED display operates strictly from the `3V3` rail to prevent 5V leakage into ESP32-S3 `GPIO 8` and `GPIO 9`.
6. **Cold Resistance Measurement:** Using a digital multimeter in resistance mode across `3V3` to `GND` and `5V` to `GND`, ensure there are no short circuits (reading must be in the kΩ range or climbing as capacitors charge) before plugging in the USB-C cable.
