add_subdirectory("${CMAKE_CURRENT_SOURCE_DIR}/../../lhsyncd" "${CMAKE_CURRENT_BINARY_DIR}/headset")
add_executable(lhsyncd frame.cpp lhsight.cpp)
target_link_libraries(lhsyncd PRIVATE lhsyncd_core)
target_link_options(lhsyncd PRIVATE -s)