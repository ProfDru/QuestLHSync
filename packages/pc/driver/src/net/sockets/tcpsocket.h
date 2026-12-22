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
class TCPSocket : Socket {

  public:
	TCPSocket();
	~TCPSocket();

	/// @brief Initiate a socket connection.
	/// @param port Port number of the client to connect to
	/// @param ip Ip address of the client ot connect to.
	bool Connect(std::uint16_t port, const std::string& ip);

  private:
	void obtain_tcp_socket();
};

} // namespace qlhs::net::sockets