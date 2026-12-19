add_executable(QuestLHSyncOverlay WIN32
  overlay_main.cpp)

target_link_libraries(QuestLHSyncOverlay PRIVATE
  qlhs_status
  openvr_api
  gdi32
  user32
  shell32
  d3d11
  dxgi)
target_compile_definitions(QuestLHSyncOverlay PRIVATE UNICODE _UNICODE)
target_compile_options(QuestLHSyncOverlay PRIVATE /utf-8)
set_windows_compile_options(QuestLHSyncOverlay)
set_target_properties(QuestLHSyncOverlay PROPERTIES OUTPUT_NAME "QuestLHSync")
set_output_directory(QuestLHSyncOverlay "${DRIVER_OUTPUT_DIR}")
add_dependencies(QuestLHSyncOverlay stage_steamvr_resources)
