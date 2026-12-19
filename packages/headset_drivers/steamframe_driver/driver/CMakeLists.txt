add_library(frame_driver SHARED xrfds.cpp)
set_target_properties(frame_driver PROPERTIES
    PREFIX "" OUTPUT_NAME "driver_questlhsync_frame"
    CXX_STANDARD 17 CXX_STANDARD_REQUIRED ON CXX_EXTENSIONS OFF
    CXX_VISIBILITY_PRESET hidden)
target_link_libraries(frame_driver PRIVATE openvr_headers)
target_compile_options(frame_driver PRIVATE -Wall -pthread)
target_link_options(frame_driver PRIVATE -pthread -s)