add_library(qlhs_status INTERFACE)
target_include_directories(qlhs_status INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}")
target_sources(qlhs_status INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/qlhs_status.h")
