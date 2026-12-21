# Modified by Alec Akin (rainmana) for the Veles fork.
find_package(Qt5 5.15 REQUIRED COMPONENTS Core Gui Widgets Network)
set(CMAKE_AUTOMOC ON)
set(WIN_DEPLOY_DIR "${CMAKE_CURRENT_BINARY_DIR}/windeployqt_output/")
set(MACDEPLOYQT_ARGS "-no-strip")
if(DEBUG)
  set(MACDEPLOYQT_ARGS ${MACDEPLOYQT_ARGS} "-use-debug-libs")
endif()
