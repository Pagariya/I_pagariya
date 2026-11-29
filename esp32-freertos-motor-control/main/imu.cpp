
#include <cstdint>

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/i2c_master.h"
#include "esp_log.h"
#include "esp_err.h"

// Hardware configuration
constexpr gpio_num_t SDA_PIN = GPIO_NUM_21;
constexpr gpio_num_t SCL_PIN = GPIO_NUM_22;

constexpr uint8_t IMU_ADDRESS = 0x68;

// IMU registers
constexpr uint8_t WHO_AM_I = 0x75;
constexpr uint8_t PWR_MGMT_1 = 0x6B;
constexpr uint8_t ACCEL_CONFIG = 0x1C;
constexpr uint8_t GYRO_CONFIG = 0x1B;
constexpr uint8_t ACCEL_XOUT_H = 0x3B;

static const char* TAG = "IMU";

static i2c_master_bus_handle_t bus = nullptr;
static i2c_master_dev_handle_t imu = nullptr;

// Initialize I2C communication
void init_i2c()
{
    i2c_master_bus_config_t bus_config = {};

    bus_config.i2c_port = I2C_NUM_0;
    bus_config.sda_io_num = SDA_PIN;
    bus_config.scl_io_num = SCL_PIN;
    bus_config.clk_source = I2C_CLK_SRC_DEFAULT;
    bus_config.glitch_ignore_cnt = 7;
    bus_config.flags.enable_internal_pullup = true;

    ESP_ERROR_CHECK(
        i2c_new_master_bus(&bus_config, &bus)
    );

    i2c_device_config_t device_config = {};

    device_config.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    device_config.device_address = IMU_ADDRESS;
    device_config.scl_speed_hz = 100000;

    ESP_ERROR_CHECK(
        i2c_master_bus_add_device(
            bus, &device_config, &imu
        )
    );
}

// Write a value to an IMU register
void write_register(uint8_t reg, uint8_t value)
{
    uint8_t data[] = {reg, value};

    ESP_ERROR_CHECK(
        i2c_master_transmit(imu, data, 2, 100)
    );
}

// Read IMU registers
void read_register(
    uint8_t reg,
    uint8_t* data,
    size_t length)
{
    ESP_ERROR_CHECK(
        i2c_master_transmit_receive(
            imu, &reg, 1, data, length, 100
        )
    );
}

// Combine two 8-bit bytes into one signed 16-bit value
int16_t combine_bytes(uint8_t high, uint8_t low)
{
    return static_cast<int16_t>(
        (static_cast<uint16_t>(high) << 8) | low
    );
}

extern "C" void app_main()
{
    init_i2c();

    // Check sensor identity
    uint8_t id = 0;
    read_register(WHO_AM_I, &id, 1);

    ESP_LOGI(TAG, "WHO_AM_I: 0x%02X", id);

    // Wake up IMU
    write_register(PWR_MGMT_1, 0x01);

    vTaskDelay(pdMS_TO_TICKS(100));

    // Accelerometer: +/- 2g
    write_register(ACCEL_CONFIG, 0x00);

    // Gyroscope: +/- 250 degrees/s
    write_register(GYRO_CONFIG, 0x00);

    while (true)
    {
        uint8_t data[14];

        read_register(ACCEL_XOUT_H, data, 14);

        // Accelerometer in m/s^2
        float ax = combine_bytes(data[0], data[1])
                   / 16384.0f * 9.80665f;

        float ay = combine_bytes(data[2], data[3])
                   / 16384.0f * 9.80665f;

        float az = combine_bytes(data[4], data[5])
                   / 16384.0f * 9.80665f;

        // Gyroscope in degrees/s
        float gx = combine_bytes(data[8], data[9])
                   / 131.0f;

        float gy = combine_bytes(data[10], data[11])
                   / 131.0f;

        float gz = combine_bytes(data[12], data[13])
                   / 131.0f;

        ESP_LOGI(TAG,
            "Accel: X=%.2f Y=%.2f Z=%.2f m/s2",
            ax, ay, az);

        ESP_LOGI(TAG,
            "Gyro:  X=%.2f Y=%.2f Z=%.2f deg/s",
            gx, gy, gz);

        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
