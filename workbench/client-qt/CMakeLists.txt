cmake_minimum_required(VERSION 3.21)
project(workbench_client LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)

find_package(Qt6 REQUIRED COMPONENTS Widgets Network)

add_executable(workbench_client
    main.cpp
    mainwindow.cpp
    mainwindow.h
)

target_link_libraries(workbench_client PRIVATE Qt6::Widgets Qt6::Network)

if(MSVC)
    target_compile_options(workbench_client PRIVATE /utf-8)
endif()
