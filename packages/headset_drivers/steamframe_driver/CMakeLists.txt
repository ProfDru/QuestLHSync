if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
  cmake_minimum_required(VERSION 3.21)
  project(QuestLHSyncFrame LANGUAGES C CXX)
  set(CMAKE_CXX_STANDARD 23)
  add_compile_options(-w)

  if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux" OR
     NOT CMAKE_SYSTEM_PROCESSOR MATCHES "^(aarch64|arm64|ARM64)$")
    message(FATAL_ERROR "The Steam Frame build requires Linux arm64.")
  endif()

  include("${CMAKE_CURRENT_SOURCE_DIR}/../ReleaseVersion.cmake")

  add_subdirectory("${QUESTLHSYNC_ROOT}/third_party/openvr" "${CMAKE_CURRENT_BINARY_DIR}/openvr")
  add_subdirectory(driver)
  add_subdirectory(frame_lhsyncd)

  find_package(Python3 REQUIRED COMPONENTS Interpreter)
  set(FRAME_MODULE_NAME "QuestLHSync-frame-v${RELEASE_VERSION}.tar.gz")
  set(FRAME_MODULE "${CMAKE_CURRENT_BINARY_DIR}/${FRAME_MODULE_NAME}")
  add_custom_command(
    OUTPUT "${FRAME_MODULE}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/packager.py"
      --daemon "$<TARGET_FILE:lhsyncd>" --driver "$<TARGET_FILE:frame_driver>" --output "${FRAME_MODULE}"
    DEPENDS lhsyncd frame_driver "${VERSION_HEADER}" "${QUESTLHSYNC_ROOT}/qlhs_version.py"
      "${CMAKE_CURRENT_SOURCE_DIR}/packager.py"
      "${CMAKE_CURRENT_SOURCE_DIR}/driver/driver.vrdrivermanifest"
      "${CMAKE_CURRENT_SOURCE_DIR}/package/install.sh"
      "${CMAKE_CURRENT_SOURCE_DIR}/package/uninstall.sh"
      "${CMAKE_CURRENT_SOURCE_DIR}/package/questlhsync.service"
    WORKING_DIRECTORY "${QUESTLHSYNC_ROOT}"
    VERBATIM)
  add_custom_target(package_frame_module
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${QUESTLHSYNC_ROOT}/out"
    COMMAND "${CMAKE_COMMAND}" -E copy "${FRAME_MODULE}" "${QUESTLHSYNC_ROOT}/out/${FRAME_MODULE_NAME}"
    DEPENDS "${FRAME_MODULE}"
    VERBATIM)
  return()
endif()

# Setup the external project using the zig toolchain.
include(ExternalProject)
if(CMAKE_GENERATOR MATCHES "^Ninja")
  set(FRAME_NINJA "${CMAKE_MAKE_PROGRAM}")
else()
  find_program(FRAME_NINJA NAMES ninja ninja-build REQUIRED)
endif()

string(SHA256 FRAME_BUILD_KEY "${QUESTLHSYNC_ZIG_EXECUTABLE}|$ENV{ZIG}|$ENV{PATH}")
string(SUBSTRING "${FRAME_BUILD_KEY}" 0 16 FRAME_BUILD_KEY)
set(FRAME_BUILD_DIR "${CMAKE_CURRENT_BINARY_DIR}/linux-arm64/${FRAME_BUILD_KEY}")
set(FRAME_SETUP_DEPENDENCY)
if(QUESTLHSYNC_AUTO_INSTALL_BUILD_TOOLS)
  list(APPEND FRAME_SETUP_DEPENDENCY setup_build_tools)
endif()

ExternalProject_Add(frame_binaries
  SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}"
  BINARY_DIR "${FRAME_BUILD_DIR}"
  DOWNLOAD_COMMAND ""
  CONFIGURE_COMMAND ""
  BUILD_COMMAND "${CMAKE_COMMAND}" -E env ${RELEASE_ENV}
    "${CMAKE_COMMAND}" --build <BINARY_DIR> --target lhsyncd frame_driver
  BUILD_ALWAYS TRUE
  INSTALL_COMMAND ""
  EXCLUDE_FROM_ALL TRUE
  DEPENDS ${FRAME_SETUP_DEPENDENCY}
  USES_TERMINAL_BUILD TRUE)

ExternalProject_Add_Step(frame_binaries configure_frame
  COMMAND "${CMAKE_COMMAND}" -E env ${RELEASE_ENV}
    "${CMAKE_COMMAND}" -S <SOURCE_DIR> -B <BINARY_DIR>
      -G Ninja
      "-DCMAKE_MAKE_PROGRAM:FILEPATH=${FRAME_NINJA}"
      "-DCMAKE_TOOLCHAIN_FILE:FILEPATH=${CMAKE_CURRENT_SOURCE_DIR}/zig_toolchain.cmake"
      "-DPython3_EXECUTABLE:FILEPATH=${Python3_EXECUTABLE}"
      -DCMAKE_BUILD_TYPE=Release
  DEPENDEES patch
  DEPENDERS build
  ALWAYS TRUE
  USES_TERMINAL TRUE)

add_custom_target(package_frame_module
  COMMAND "${CMAKE_COMMAND}" -E env ${RELEASE_ENV}
    "${CMAKE_COMMAND}" --build "${FRAME_BUILD_DIR}" --target package_frame_module
  DEPENDS frame_binaries
  WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}"
  USES_TERMINAL
  VERBATIM)

add_subdirectory(installer)
