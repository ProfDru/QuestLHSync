#pragma once

#include "socket_base.h"

#include <array>
#include <exception>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <vector>
#include <winsock2.h>

namespace qlhs::net::sockets {
class UDPSocket : public Socket {

  public:
	UDPSocket();
	~UDPSocket();

	/// @brief Set this to be a broadcast socket
	void SetBroadcast();

	/// @brief Set this as a broadcast socket
	/// @param port Port to bind it to
	void BindToAllNetworkInterfaces(std::uint16_t port);

	/// @brief Broadcast a message.
	void BroadcastMessage(std::span<const char> bytes);

  private:
	void obtain_udp_socket();
};

} // namespace qlhs::net::sockets