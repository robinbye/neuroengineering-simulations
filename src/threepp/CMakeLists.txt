cmake_minimum_required(VERSION 3.19)
project(air_hockey_room CXX)

# threepp changes quickly, so this is one fixed version of it.
include(FetchContent)
set(THREEPP_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(THREEPP_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(THREEPP_WITH_AUDIO OFF CACHE BOOL "" FORCE)
FetchContent_Declare(threepp
        GIT_REPOSITORY https://github.com/markaren/threepp.git
        GIT_TAG 9a68803a34e01fdffb49980221d7d69f372c3052)
FetchContent_MakeAvailable(threepp)

if (EMSCRIPTEN) # the web page
    add_executable(threepp-room room.cpp web.cpp)
    target_compile_features(threepp-room PRIVATE cxx_std_20)
    target_link_libraries(threepp-room PRIVATE threepp::threepp)

    # One JavaScript file with everything in it, so that the page also works when it
    # is opened straight from a folder.
    target_link_options(threepp-room PRIVATE
            -sSINGLE_FILE=1 -sMODULARIZE=1 -sEXPORT_NAME=ThreeppRoom -sENVIRONMENT=web
            -sFULL_ES3=1 -sMIN_WEBGL_VERSION=2 -sMAX_WEBGL_VERSION=2
            -sALLOW_MEMORY_GROWTH=1 -sFILESYSTEM=0
            "-sEXPORTED_RUNTIME_METHODS=GL,HEAPF32,HEAPU8" "-sEXPORTED_FUNCTIONS=_malloc")
    set_target_properties(threepp-room PROPERTIES
            RUNTIME_OUTPUT_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}/../../docs/air-hockey/vendor)
else () # the desktop program
    add_executable(air-hockey room.cpp motion.cpp ball.cpp pictures.cpp desktop.cpp)
    target_compile_features(air-hockey PRIVATE cxx_std_20)
    target_link_libraries(air-hockey PRIVATE threepp::threepp)
    # desktop.cpp waits for the mouse and the keys with threepp's own GLFW.
    target_include_directories(air-hockey PRIVATE ${threepp_SOURCE_DIR}/src/external/glfw/include)
    # Without the compiler's own libraries, the program also runs on other computers.
    if (WIN32)
        target_link_options(air-hockey PRIVATE -static -mwindows)
    elseif (NOT APPLE)
        target_link_options(air-hockey PRIVATE -static-libstdc++ -static-libgcc)
    endif ()
endif ()
