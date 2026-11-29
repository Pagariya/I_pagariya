
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/ledc.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_err.h"
#include <cstdint>

// Hardware configuration
constexpr gpio_num_t SERVO_PIN = GPIO_NUM_18;

// PWM configuration
constexpr uint32_t PWM_FREQ = 50;
constexpr uint32_t PWM_RESOLUTION = 14;
constexpr uint32_t PWM_MAX = (1U << PWM_RESOLUTION) - 1;

constexpr float PWM_PERIOD_US = 1000000.0f / PWM_FREQ;

// Servo pulse-width configuration
constexpr float MIN_PULSE_US = 800.0f;
constexpr float MAX_PULSE_US = 2200.0f;

static const char* TAG = "SERVO";

// Initialize hardware PWM
void init_servo()
{
    ledc_timer_config_t timer = {};

    timer.speed_mode = LEDC_LOW_SPEED_MODE;
    timer.timer_num = LEDC_TIMER_0;
    timer.duty_resolution = LEDC_TIMER_14_BIT;
    timer.freq_hz = PWM_FREQ;
    timer.clk_cfg = LEDC_AUTO_CLK;

    ESP_ERROR_CHECK(ledc_timer_config(&timer));

    ledc_channel_config_t channel = {};

    channel.gpio_num = SERVO_PIN;
    channel.speed_mode = LEDC_LOW_SPEED_MODE;
    channel.channel = LEDC_CHANNEL_0;
    channel.timer_sel = LEDC_TIMER_0;
    channel.duty = 0;
    channel.hpoint = 0;

    ESP_ERROR_CHECK(ledc_channel_config(&channel));

    ESP_LOGI(TAG, "Servo initialized on GPIO %d", SERVO_PIN);
}

// Convert desired angle into PWM duty cycle
void set_servo_angle(float angle)
{
    // Limit commanded angle
    if (angle < 0.0f)
        angle = 0.0f;

    if (angle > 180.0f)
        angle = 180.0f;

    // Convert angle to pulse width
    float pulse_us = MIN_PULSE_US +
        (angle / 180.0f) *
        (MAX_PULSE_US - MIN_PULSE_US);

    // Convert pulse width to duty cycle
    uint32_t duty = static_cast<uint32_t>(
        (pulse_us / PWM_PERIOD_US) * PWM_MAX
    );

    // Set PWM duty cycle
    ESP_ERROR_CHECK(ledc_set_duty(
        LEDC_LOW_SPEED_MODE,
        LEDC_CHANNEL_0,
        duty
    ));

    // Apply PWM update
    ESP_ERROR_CHECK(ledc_update_duty(
        LEDC_LOW_SPEED_MODE,
        LEDC_CHANNEL_0
    ));

    ESP_LOGI(TAG,
        "Angle: %.1f deg | Pulse: %.1f us | Duty: %lu",
        angle,
        pulse_us,
        static_cast<unsigned long>(duty)
    );
}

// FreeRTOS servo control task
void servo_task(void* arg)
{
    constexpr float angles[] = {
        90.0f,
        20.0f,
        90.0f,
        160.0f
    };

    constexpr TickType_t period = pdMS_TO_TICKS(3000);

    TickType_t last_wake_time = xTaskGetTickCount();

    while (true)
    {
        for (float angle : angles)
        {
            set_servo_angle(angle);

            // Periodic scheduling without cumulative drift
            xTaskDelayUntil(&last_wake_time, period);
        }
    }
}

// Application entry point
extern "C" void app_main()
{
    init_servo();

    BaseType_t result = xTaskCreate(
        servo_task,
        "servo_task",
        4096,
        nullptr,
        5,
        nullptr
    );

    if (result != pdPASS)
    {
        ESP_LOGE(TAG, "Failed to create servo task");
    }
}
