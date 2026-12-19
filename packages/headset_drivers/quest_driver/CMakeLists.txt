if(CMAKE_SOURCE_DIR STREQUAL CMAKE_CURRENT_SOURCE_DIR)
  cmake_minimum_required(VERSION 3.21)
  project(QuestLHSyncQuestDaemon LANGUAGES C)

  if(NOT ANDROID OR NOT ANDROID_ABI STREQUAL "arm64-v8a")
    message(FATAL_ERROR "The Quest daemon requires the Android NDK and arm64-v8a ABI.")
  endif()

  include("${CMAKE_CURRENT_SOURCE_DIR}/../ReleaseVersion.cmake")

  add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/../lhsyncd" "${CMAKE_CURRENT_BINARY_DIR}/headset")
  target_compile_options(lhsyncd_core PRIVATE -Wno-unused-result -fPIE)
  add_executable(lhsyncd src/quest.c)
  target_compile_options(lhsyncd PRIVATE -Wno-unused-result -fPIE)
  target_link_options(lhsyncd PRIVATE -pie -s)
  target_link_libraries(lhsyncd PRIVATE lhsyncd_core log)

  find_package(Python3 REQUIRED COMPONENTS Interpreter)
  set(QUEST_MODULE_NAME "QuestLHSync-quest-module-${RELEASE_VERSION}.zip")
  set(QUEST_MODULE "${CMAKE_CURRENT_BINARY_DIR}/${QUEST_MODULE_NAME}")
  file(GLOB FRIDA_CACHE CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/frida/frida-inject-*")
  add_custom_command(
    OUTPUT "${QUEST_MODULE}"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_CURRENT_SOURCE_DIR}/build_module.py"
      --daemon "$<TARGET_FILE:lhsyncd>" --output "${QUEST_MODULE}"
    DEPENDS lhsyncd "${VERSION_HEADER}" "${QUESTLHSYNC_ROOT}/qlhs_version.py"
      "${CMAKE_CURRENT_SOURCE_DIR}/build_module.py"
      "${CMAKE_CURRENT_SOURCE_DIR}/src/lhsight.js"
      "${CMAKE_CURRENT_SOURCE_DIR}/src/lhsight.c"
      "${CMAKE_CURRENT_SOURCE_DIR}/module/module.prop.in"
      "${CMAKE_CURRENT_SOURCE_DIR}/module/META-INF/com/google/android/update-binary"
      "${CMAKE_CURRENT_SOURCE_DIR}/module/META-INF/com/google/android/updater-script"
      "${CMAKE_CURRENT_SOURCE_DIR}/module/service.sh"
      "${CMAKE_CURRENT_SOURCE_DIR}/module/customize.sh"
      "${CMAKE_CURRENT_SOURCE_DIR}/module/uninstall.sh"
      ${FRIDA_CACHE}
    WORKING_DIRECTORY "${QUESTLHSYNC_ROOT}"
    VERBATIM)
  add_custom_target(package_quest_module
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${QUESTLHSYNC_ROOT}/out"
    COMMAND "${CMAKE_COMMAND}" -E copy "${QUEST_MODULE}" "${QUESTLHSYNC_ROOT}/out/${QUEST_MODULE_NAME}"
    DEPENDS "${QUEST_MODULE}"
    VERBATIM)
  return()
endif()

include(ExternalProject)

if(CMAKE_GENERATOR MATCHES "^Ninja")
  set(QUEST_NINJA "${CMAKE_MAKE_PROGRAM}")
else()
  find_program(QUEST_NINJA NAMES ninja ninja-build REQUIRED)
endif()

if(QUESTLHSYNC_ANDROID_SDK_ROOT)
  set(QUEST_SDK "${QUESTLHSYNC_ANDROID_SDK_ROOT}")
elseif(NOT "$ENV{ANDROID_HOME}" STREQUAL "")
  set(QUEST_SDK "$ENV{ANDROID_HOME}")
elseif(NOT "$ENV{ANDROID_SDK_ROOT}" STREQUAL "")
  set(QUEST_SDK "$ENV{ANDROID_SDK_ROOT}")
else()
  set(QUEST_SDK "$ENV{LOCALAPPDATA}/Android/Sdk")
endif()
file(TO_CMAKE_PATH "${QUEST_SDK}" QUEST_SDK)
file(GLOB QUEST_NDK_CANDIDATES LIST_DIRECTORIES true CONFIGURE_DEPENDS "${QUEST_SDK}/ndk/*")
string(SHA256 QUEST_BUILD_KEY
  "${QUESTLHSYNC_ANDROID_NDK_HOME}|${QUEST_SDK}|$ENV{ANDROID_NDK_HOME}|$ENV{ANDROID_NDK_ROOT}|${QUEST_NDK_CANDIDATES}")
string(SUBSTRING "${QUEST_BUILD_KEY}" 0 16 QUEST_BUILD_KEY)
set(QUEST_BUILD_DIR "${CMAKE_CURRENT_BINARY_DIR}/android/${QUEST_BUILD_KEY}")

set(QUEST_SETUP_DEPENDENCY)
if(QUESTLHSYNC_AUTO_INSTALL_BUILD_TOOLS)
  list(APPEND QUEST_SETUP_DEPENDENCY setup_build_tools)
endif()

ExternalProject_Add(quest_daemon
  SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}"
  BINARY_DIR "${QUEST_BUILD_DIR}"
  DOWNLOAD_COMMAND ""
  CONFIGURE_COMMAND ""
  BUILD_COMMAND "${CMAKE_COMMAND}" -E env ${RELEASE_ENV}
    "${CMAKE_COMMAND}" --build <BINARY_DIR> --target lhsyncd
  BUILD_ALWAYS TRUE
  INSTALL_COMMAND ""
  EXCLUDE_FROM_ALL TRUE
  DEPENDS ${QUEST_SETUP_DEPENDENCY}
  USES_TERMINAL_BUILD TRUE)

# Resolve the NDK after optional setup and recheck it on each build.
ExternalProject_Add_Step(quest_daemon configure_android
  COMMAND "${CMAKE_COMMAND}" -E env ${RELEASE_ENV}
    "${CMAKE_COMMAND}" -S <SOURCE_DIR> -B <BINARY_DIR>
      -G Ninja
      "-DCMAKE_MAKE_PROGRAM:FILEPATH=${QUEST_NINJA}"
      "-DCMAKE_TOOLCHAIN_FILE:FILEPATH=${CMAKE_CURRENT_SOURCE_DIR}/android_toolchain.cmake"
      "-DPython3_EXECUTABLE:FILEPATH=${Python3_EXECUTABLE}"
      -DANDROID_ABI=arm64-v8a
      -DANDROID_PLATFORM=android-29
      -DCMAKE_BUILD_TYPE=Release
  DEPENDEES patch
  DEPENDERS build
  ALWAYS TRUE
  USES_TERMINAL TRUE)

add_custom_target(package_quest_module
  COMMAND "${CMAKE_COMMAND}" -E env ${RELEASE_ENV}
    "${CMAKE_COMMAND}" --build "${QUEST_BUILD_DIR}" --target package_quest_module
  DEPENDS quest_daemon
  WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}"
  USES_TERMINAL
  VERBATIM)
