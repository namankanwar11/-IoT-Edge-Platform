cmake_minimum_required(VERSION 3.15)
project(micro-swarm)

add_subdirectory(core)

# pybind11 extension module
include(FetchContent)
FetchContent_Declare(
    pybind11
    GIT_REPOSITORY https://github.com/pybind/pybind11.git
    GIT_TAG v2.12.0
)
FetchContent_MakeAvailable(pybind11)

add_subdirectory(bridge)
