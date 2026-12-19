add_executable(QuestLHSyncInstaller WIN32
  installer_main.cpp)

target_link_libraries(QuestLHSyncInstaller PRIVATE
  winhttp
  gdi32
  user32
  dwmapi)
target_compile_definitions(QuestLHSyncInstaller PRIVATE UNICODE _UNICODE)
target_compile_options(QuestLHSyncInstaller PRIVATE /utf-8)
set_windows_compile_options(QuestLHSyncInstaller)
set_target_properties(QuestLHSyncInstaller PROPERTIES
  OUTPUT_NAME "QuestLHSync-Installer")
set_output_directory(QuestLHSyncInstaller "${OUT_DIR}")
