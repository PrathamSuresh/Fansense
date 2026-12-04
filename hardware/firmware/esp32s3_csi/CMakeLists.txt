cmake_minimum_required(VERSION 3.16)

# Connection helper supplied with ESP-IDF; credentials are entered via menuconfig.
set(EXTRA_COMPONENT_DIRS "$ENV{IDF_PATH}/examples/common_components/protocol_examples_common")
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(fansense_csi_receiver)
