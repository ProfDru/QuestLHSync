
#pragma once
#include <string>
namespace qlhs::session {
/// @brief Data required to start a new headset session
struct HeadsetInfo {
	std::string address;
	uint16_t port;
	std::string serial;
	std::string model;
	int version;
};
} // namespace qlhs::session