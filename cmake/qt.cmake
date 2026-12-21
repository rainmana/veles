# Modified by Alec Akin (rainmana) for the Veles fork.
find_package(Qt5 5.15 REQUIRED COMPONENTS Core Gui Widgets Network)
set(CMAKE_AUTOMOC ON)
set(WIN_DEPLOY_DIR "${CMAKE_CURRENT_BINARY_DIR}/windeployqt_output/")
