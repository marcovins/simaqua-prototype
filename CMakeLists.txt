cmake_minimum_required(VERSION 3.16)
project(simaqua_core LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(simaqua_core src/core/Controller.cpp)
target_include_directories(simaqua_core PUBLIC include)
target_compile_options(simaqua_core PRIVATE -Wall -Wextra -Wpedantic)

add_executable(simaqua_tests test/native/test_controller.cpp)
target_link_libraries(simaqua_tests PRIVATE simaqua_core)
target_compile_options(simaqua_tests PRIVATE -Wall -Wextra -Wpedantic)

enable_testing()
add_test(NAME simaqua_tests COMMAND simaqua_tests)

