#include "tcpsocket.h"

#include <WinSock2.h>
#include <iostream>
#include <string>
#include <winsock2.h>
#include <ws2tcpip.h>

namespace qlhs::net::sockets {

TCPSocket::TCPSocket() : Socket() { obtain_tcp_socket(); }

void TCPSocket::obtain_tcp_socket() {
	SOCKET sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
	check_socket_error(sock);

	held_socket = sock;
}

bool TCPSocket::Connect(std::uint16_t port, const std::string& ip) {
	// First we get the address info
	addrinfo hint{.ai_family = AF_INET, .ai_socktype = SOCK_STREAM};
	addrinfo* res = nullptr;
	std::array<char, 16> port_char;
	snprintf(port_char.data(), port_char.size(), "%d", port);
	if (getaddrinfo(ip.c_str(), port_char.data(), &hint, &res) != 0 || !res) {
		// Not sure on the conditions where this returns nothing.
		return false;
	}

	// Now we do the connection.
	auto connection_result = connect(held_socket, res->ai_addr, static_cast<int>(res->ai_addrlen));

	// Free the addr info before we check for an error so we don't leak if we throw
	freeaddrinfo(res);
	check_socket_error(connection_result);
	return true;
}

TCPSocket::~TCPSocket() { cleanup_socket(); }

} // namespace qlhs::net::sockets