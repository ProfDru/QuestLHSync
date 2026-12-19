cmake_minimum_required(VERSION 3.21)

project(QuestLHSync LANGUAGES C CXX)

if(NOT WIN32 OR NOT MSVC)
  message(FATAL_ERROR "QuestLHSync's PC targets require 64-bit Windows and MSVC.")
endif()

if(NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
  message(FATAL_ERROR "QuestLHSync's PC targets require a 64-bit build.")
endif()

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded")

# Add an option so linting can be toggled on/off
option(ENABLE_LINTER "Run clang-tidy during build" OFF)

if(ENABLE_LINTER)
    find_program(CLANG_TIDY_EXE NAMES "clang-tidy")
    if(CLANG_TIDY_EXE)
        # Set the linter command and arguments
        set(CMAKE_CXX_CLANG_TIDY "${CLANG_TIDY_EXE}")
        # For C projects, use: set(CMAKE_C_CLANG_TIDY ...)
    else()
        message(WARNING "clang-tidy requested but executable not found.")
    endif()
endif()


set(QUESTLHSYNC_ANDROID_SDK_ROOT "" CACHE PATH "Android SDK root containing the ndk directory")
set(QUESTLHSYNC_ANDROID_NDK_HOME "" CACHE PATH "Path to a specific Android NDK installation")
set(QUESTLHSYNC_ZIG_EXECUTABLE "" CACHE FILEPATH "Path to zig.exe for Steam Frame cross-compilation")
option(QUESTLHSYNC_AUTO_INSTALL_BUILD_TOOLS
  "If Zig or the Android NDK are missing, automatically download them when building." OFF)

if(QUESTLHSYNC_ANDROID_SDK_ROOT AND NOT IS_DIRECTORY "${QUESTLHSYNC_ANDROID_SDK_ROOT}")
  message(FATAL_ERROR "QUESTLHSYNC_ANDROID_SDK_ROOT is not a directory: ${QUESTLHSYNC_ANDROID_SDK_ROOT}")
endif()
if(QUESTLHSYNC_ANDROID_NDK_HOME AND NOT IS_DIRECTORY "${QUESTLHSYNC_ANDROID_NDK_HOME}")
  message(FATAL_ERROR "QUESTLHSYNC_ANDROID_NDK_HOME is not a directory: ${QUESTLHSYNC_ANDROID_NDK_HOME}")
endif()
if(QUESTLHSYNC_ZIG_EXECUTABLE AND
  (NOT EXISTS "${QUESTLHSYNC_ZIG_EXECUTABLE}" OR IS_DIRECTORY "${QUESTLHSYNC_ZIG_EXECUTABLE}"))
  message(FATAL_ERROR "QUESTLHSYNC_ZIG_EXECUTABLE is not a file: ${QUESTLHSYNC_ZIG_EXECUTABLE}")
endif()

set(MINHOOK_ROOT "${PROJECT_SOURCE_DIR}/third_party/minhook")
set(OUT_DIR "${PROJECT_SOURCE_DIR}/out")
set(DRIVER_PACKAGE_DIR "${OUT_DIR}/steamvr/questlhsync")
set(DRIVER_OUTPUT_DIR "${DRIVER_PACKAGE_DIR}/bin/win64")

function(set_output_directory target directory)
  set_target_properties(${target} PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${directory}"
    RUNTIME_OUTPUT_DIRECTORY_DEBUG "${directory}"
    RUNTIME_OUTPUT_DIRECTORY_RELEASE "${directory}"
    RUNTIME_OUTPUT_DIRECTORY_RELWITHDEBINFO "${directory}"
    RUNTIME_OUTPUT_DIRECTORY_MINSIZEREL "${directory}")
endfunction()

function(set_windows_compile_options target)
  target_compile_options(${target} PRIVATE /W3 /EHsc)
  target_compile_definitions(${target} PRIVATE
    NOMINMAX
    WIN32_LEAN_AND_MEAN
    _CRT_SECURE_NO_WARNINGS)
endfunction()

find_package(Python3 REQUIRED COMPONENTS Interpreter)

add_custom_target(package_release
  COMMAND "${Python3_EXECUTABLE}" "${PROJECT_SOURCE_DIR}/release.py"
  DEPENDS
    questlhsync_driver
    QuestLHSyncOverlay
    QuestLHSyncInstaller
    package_quest_module
    package_frame_module
  WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}"
  USES_TERMINAL
  VERBATIM)

add_subdirectory(third_party)
add_subdirectory(packages)
