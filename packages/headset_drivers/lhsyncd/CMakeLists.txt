add_library(lhsyncd_core OBJECT lhsyncd.c)
target_include_directories(lhsyncd_core PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_compile_definitions(lhsyncd_core PUBLIC "MODULE_VERSION=\"v${RELEASE_VERSION}\"")
target_compile_options(lhsyncd_core PUBLIC -Wall)
