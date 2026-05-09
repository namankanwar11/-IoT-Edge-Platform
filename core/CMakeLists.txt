cmake_minimum_required(VERSION 3.15)
project(microswarm_core)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Fetch cpp-httplib for the REST server
include(FetchContent)
FetchContent_Declare(
    cpp_httplib
    GIT_REPOSITORY https://github.com/yhirose/cpp-httplib.git
    GIT_TAG v0.14.3
)
FetchContent_MakeAvailable(cpp_httplib)

# Fetch llama.cpp for the LLMEngine
set(LLAMA_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(LLAMA_BUILD_SERVER OFF CACHE BOOL "" FORCE)
FetchContent_Declare(
    llama
    GIT_REPOSITORY https://github.com/ggerganov/llama.cpp.git
    GIT_TAG master
)
FetchContent_MakeAvailable(llama)

add_executable(microswarm
    main.cpp
    LLMEngine.cpp
    SwarmOrchestrator.cpp
)

target_include_directories(microswarm PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})

find_package(Threads REQUIRED)

target_link_libraries(microswarm PRIVATE 
    Threads::Threads 
    httplib::httplib 
    llama
)

