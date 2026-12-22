add_custom_target(stage_steamvr_resources
  COMMAND "${CMAKE_COMMAND}" -E make_directory
    "${DRIVER_PACKAGE_DIR}/resources/settings" "${DRIVER_OUTPUT_DIR}"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
    "${CMAKE_CURRENT_SOURCE_DIR}/steamvr/driver.vrdrivermanifest"
    "${DRIVER_PACKAGE_DIR}/driver.vrdrivermanifest"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
    "${CMAKE_CURRENT_SOURCE_DIR}/steamvr/resources/settings/default.vrsettings"
    "${DRIVER_PACKAGE_DIR}/resources/settings/default.vrsettings"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different
    "$<TARGET_FILE:openvr_api>" "${DRIVER_OUTPUT_DIR}/openvr_api.dll"
  VERBATIM)

add_library(driver_core STATIC
  src/sync.cpp
  src/net.cpp
  src/net/net.cpp
  src/net/sockets/tcpsocket.cpp
  src/net/sockets/udpsocket.cpp
  src/net/sockets/socket_base.cpp
  src/net/sockets/wsatoken.cpp
  src/session/discovery.cpp
  src/session/headset_info.cpp
)
target_include_directories(driver_core PUBLIC src/)
target_link_libraries(driver_core PRIVATE ws2_32 iphlpapi)
target_compile_options(driver_core PRIVATE /utf-8)
set_windows_compile_options(driver_core)

add_library(questlhsync_driver SHARED
  src/driver_main.cpp
  src/gravity.cpp
  src/relations.cpp
)
target_link_libraries(questlhsync_driver PRIVATE
  driver_core
  openvr_headers
  qlhs_status
  minhook
  ws2_32
  iphlpapi
  shell32
  ole32
  setupapi
  hid)
target_include_directories(questlhsync_driver PUBLIC src/)
set_windows_compile_options(questlhsync_driver)
set_target_properties(questlhsync_driver PROPERTIES
  PREFIX ""
  OUTPUT_NAME "driver_questlhsync")
set_output_directory(questlhsync_driver "${DRIVER_OUTPUT_DIR}")
add_dependencies(questlhsync_driver stage_steamvr_resources)
