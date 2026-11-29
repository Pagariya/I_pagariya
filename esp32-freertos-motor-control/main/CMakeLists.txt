# Servo motor test
# idf_component_register(
#     SRCS "main.cpp"
#     INCLUDE_DIRS "."
#     REQUIRES esp_driver_ledc esp_driver_gpio
# )

# IMU test
idf_component_register(
    SRCS "imu.cpp"
    INCLUDE_DIRS "."
    REQUIRES esp_driver_i2c esp_timer
)