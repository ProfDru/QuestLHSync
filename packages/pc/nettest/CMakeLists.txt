add_executable(qlhs_nettest nettest.cpp)

target_link_libraries(qlhs_nettest PRIVATE driver_core)
target_compile_options(qlhs_nettest PRIVATE /utf-8)
set_windows_compile_options(qlhs_nettest)
set_output_directory(qlhs_nettest "${OUT_DIR}")