cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(sct_tag_firmware)

file(GLOB core src/core/*.c)
target_include_directories(app PRIVATE src src/core third_party/qrcodegen)
target_sources(app PRIVATE ${core} src/fonts/fonts.c third_party/qrcodegen/qrcodegen.c
	src/main.c src/accel.c src/battery.c src/ble.c src/crypto.c src/epd.c src/keys.c src/store.c)
target_sources_ifdef(CONFIG_SCT_SHELL app PRIVATE src/bringup.c)
