

add_library(minhook STATIC
  "${MINHOOK_ROOT}/src/buffer.c"
  "${MINHOOK_ROOT}/src/hook.c"
  "${MINHOOK_ROOT}/src/trampoline.c"
  "${MINHOOK_ROOT}/src/hde/hde64.c")

target_include_directories(minhook PUBLIC "${MINHOOK_ROOT}/include")
