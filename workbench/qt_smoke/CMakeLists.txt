cmake_minimum_required(VERSION 3.21)
project(workbench_qt_smoke LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

# Finds Qt 6 via CMAKE_PREFIX_PATH, e.g. D:/Qt/6.8.3/msvc2022_64
find_package(Qt6 REQUIRED COMPONENTS Widgets Network)

add_executable(workbench_qt_smoke WIN32 main.cpp)
target_link_libraries(workbench_qt_smoke PRIVATE Qt6::Widgets Qt6::Network)
