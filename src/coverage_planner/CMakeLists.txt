cmake_minimum_required(VERSION 3.8)
project(coverage_planner)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

add_executable(coverage_node src/coverage_node.cpp)
target_include_directories(coverage_node PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)

ament_target_dependencies(coverage_node
  rclcpp
  nav_msgs
  geometry_msgs
)

# Linkar diretamente com a biblioteca Fields2Cover instalada no sistema
target_link_libraries(coverage_node Fields2Cover)

install(TARGETS coverage_node
  DESTINATION lib/${PROJECT_NAME})

ament_package()
