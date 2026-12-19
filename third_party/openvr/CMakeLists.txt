add_library(openvr_headers INTERFACE)
target_include_directories(openvr_headers INTERFACE "${CMAKE_CURRENT_SOURCE_DIR}/headers")

if(WIN32)
  add_library(openvr_api SHARED IMPORTED GLOBAL)
  set_target_properties(openvr_api PROPERTIES
    IMPORTED_IMPLIB "${CMAKE_CURRENT_SOURCE_DIR}/lib/win64/openvr_api.lib"
    IMPORTED_LOCATION "${CMAKE_CURRENT_SOURCE_DIR}/bin/win64/openvr_api.dll")
  target_link_libraries(openvr_api INTERFACE openvr_headers)
endif()
