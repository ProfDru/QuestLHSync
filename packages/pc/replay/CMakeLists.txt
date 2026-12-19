add_executable(qlhs_replay replay.cpp)

target_link_libraries(qlhs_replay PRIVATE driver_core)
set_windows_compile_options(qlhs_replay)
set_output_directory(qlhs_replay "${OUT_DIR}")


