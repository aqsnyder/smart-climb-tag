cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(sct_core_tests)

set(FW ${CMAKE_CURRENT_SOURCE_DIR}/../..)
file(GLOB core ${FW}/src/core/*.c)
target_include_directories(app PRIVATE ${FW}/src/core ${FW}/third_party/qrcodegen)
target_sources(app PRIVATE src/main.c src/hmac_host.c ${core} ${FW}/src/fonts/fonts.c
	${FW}/third_party/qrcodegen/qrcodegen.c)
