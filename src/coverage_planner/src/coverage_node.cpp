#include <memory>
#include <vector>
#include <cmath>
#include "rclcpp/rclcpp.hpp"
#include "nav_msgs/msg/path.hpp"
#include "geometry_msgs/msg/pose_stamped.hpp"
#include "fields2cover.h" 

class CoverageNode : public rclcpp::Node
{
public:
  CoverageNode() : Node("coverage_node")
  {
    publisher_ = this->create_publisher<nav_msgs::msg::Path>("/plan", 10);
    
    timer_ = this->create_wall_timer(
      std::chrono::seconds(2), std::bind(&CoverageNode::generate_and_publish_path, this));
      
    RCLCPP_INFO(this->get_logger(), "Coverage Node iniciado. Aguardando para publicar...");
  }

private:
  void generate_and_publish_path()
  {
    // 1. Definir a Área (Quadrado 2x2m)
    F2CField field;
    F2CCells cells;
    F2CCell cell;
    F2CLinearRing ring;
    ring.addPoint(0.0, 0.0);
    ring.addPoint(2.0, 0.0);
    ring.addPoint(2.0, 2.0);
    ring.addPoint(0.0, 2.0);
    ring.addPoint(0.0, 0.0);
    cell.addRing(ring);
    cells.addGeometry(cell);
    field.field = cells;

    // 2. Configurar o Robô
    F2CRobot robot(0.3, 0.3); 
    robot.setMinRadius(0.1);

    // 3. Gerar o Caminho
    f2c::pp::PathPlanning path_planner;
    f2c::sg::BruteForce swath_generator;
    f2c::rp::BoustrophedonOrder route_planner;
    
    auto swaths = swath_generator.generateSwaths(M_PI, robot.op_width, field.field);
    auto route = route_planner.genSortedSwaths(swaths);
    F2CPath path = path_planner.searchBestPath(robot, route, f2c::pp::DubinsCurves());

    // 4. Converter para ROS 2 (Manual)
    nav_msgs::msg::Path ros_path;
    ros_path.header.stamp = this->now();
    ros_path.header.frame_id = "map";

    for (const auto& state : path.states) {
      geometry_msgs::msg::PoseStamped pose;
      pose.header = ros_path.header;
      
      pose.pose.position.x = state.point.getX();
      pose.pose.position.y = state.point.getY();
      pose.pose.position.z = 0.0;
      
      // Orientação (Quaternion simples a partir do ângulo yaw)
      pose.pose.orientation.w = cos(state.angle / 2.0);
      pose.pose.orientation.z = sin(state.angle / 2.0);
      
      ros_path.poses.push_back(pose);
    }

    publisher_->publish(ros_path);
    RCLCPP_INFO(this->get_logger(), "Caminho publicado com %zu pontos", ros_path.poses.size());
  }

  rclcpp::Publisher<nav_msgs::msg::Path>::SharedPtr publisher_;
  rclcpp::TimerBase::SharedPtr timer_;
};

int main(int argc, char * argv[])
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<CoverageNode>());
  rclcpp::shutdown();
  return 0;
}
