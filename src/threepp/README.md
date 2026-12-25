# The air hockey scene in threepp

The 3D scene on the [air hockey page](https://robinbye.github.io/neuroengineering-simulations/air-hockey/)
is drawn with [threepp](https://github.com/markaren/threepp), Lars Ivar Hatledal's C++ library.
Emscripten compiles it to WebAssembly, which runs in the browser.

* `room.hpp` and `room.cpp`: the room, the table, the observer, the arm and the puck
* `web.cpp`: the functions that the page calls, through `docs/air-hockey/room.js`

The geodesics and the arm's movements are not here. They are in `geometry.js` and `arm.js` in
[`docs/air-hockey`](../../docs/air-hockey).

## Build

You only need this after a change to the C++ code. The result is
`docs/air-hockey/vendor/threepp-room.js`, which is kept in the repository so that the page
works without a build. Install [Emscripten](https://emscripten.org/docs/getting_started/downloads.html)
5.0.6 (the version that threepp itself uses), CMake and Ninja, and run this from the top of the
repository:

    emcmake cmake -S src/threepp -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
    cmake --build build

The first build downloads threepp and takes several minutes. threepp changes quickly, so
`CMakeLists.txt` names the exact version. To try a newer one, change `GIT_TAG` there.
