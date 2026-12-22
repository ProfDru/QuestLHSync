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

void UDPSocket::BroadcastMessage(std::span<const char> bytes) {
	sockaddr_in broadcast{};
	broadcast.sin_family = AF_INET;
	if (!port) {
		throw SocketException("Tried to broadcast on an unbound socket.");
	}

	broadcast.sin_port = htons(*port);
	broadcast.sin_addr.s_addr = INADDR_BROADCAST;

	// We have to do the -1 for the size since the message will include the null terminator, which it didn't used to.
	// It's annoying but I can't think of a better way to have this statically checked right now.
	auto res = sendto(held_socket, bytes.data(), static_cast<int>(bytes.size()) - 1, 0, reinterpret_cast<const sockaddr*>(&broadcast),
					  sizeof(broadcast));
	check_socket_error(res);
}
} // namespace qlhs::net::sockets
