#include "udpsocket.h"

#include <WinSock2.h>
#include <winsock2.h>
#include <ws2tcpip.h>

namespace qlhs::net::sockets {
UDPSocket::UDPSocket() : Socket() { obtain_udp_socket(); }

UDPSocket::~UDPSocket() { cleanup_socket(); }

void UDPSocket::obtain_udp_socket() {
	SOCKET sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
	check_socket_error(sock);

	held_socket = sock;
}

BOOL broadcast = TRUE;
void UDPSocket::SetBroadcast() {
	check_socket_error(setsockopt(held_socket, SOL_SOCKET, SO_BROADCAST, reinterpret_cast<const char*>(&broadcast), sizeof(broadcast)));
}

void UDPSocket::BindToAllNetworkInterfaces(std::uint16_t port) {
	// Bind it to all network interfaces
	sockaddr_in addresses{.sin_family = AF_INET, .sin_port = htons(port)};
	addresses.sin_addr.s_addr = htonl(INADDR_ANY);

	check_socket_error(bind(held_socket, reinterpret_cast<sockaddr*>(&addresses), sizeof(addresses)));
}
} // namespace qlhs::net::sockets
