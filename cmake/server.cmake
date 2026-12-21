# Modified by Alec Akin (rainmana) for the Veles fork.
# Keep the same source layout during development and after installation.
# Python dependencies belong to the selected interpreter, never a CMake download.
if(WIN32)
  set(SERVER_DESTINATION "veles-server")
elseif(APPLE)
  set(SERVER_DESTINATION "veles.app/Contents/Resources/veles-server")
else()
  set(SERVER_DESTINATION "share/veles-server")
endif()

# Stage server sources only, never local keys, databases or environments.
file(GLOB_RECURSE SERVER_MODULES CONFIGURE_DEPENDS RELATIVE "${PYTHON_DIR}"
     "${PYTHON_DIR}/veles/*.py")
list(APPEND SERVER_MODULES srv.py requirements.txt veles/tests/proto/wire-v1.json)
foreach(module IN LISTS SERVER_MODULES)
  get_filename_component(subdir "${module}" DIRECTORY)
  file(GENERATE OUTPUT "$<TARGET_FILE_DIR:main_exe>/python/${module}"
       INPUT "${PYTHON_DIR}/${module}")
  install(FILES "${PYTHON_DIR}/${module}" DESTINATION "${SERVER_DESTINATION}/${subdir}"
          COMPONENT server)
endforeach()
