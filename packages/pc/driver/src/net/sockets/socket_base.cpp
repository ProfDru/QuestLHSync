#include "socket_base.h"

#include <WS2tcpip.h>
#include <array>
#include <exception>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace qlhs::net::sockets {

Socket::Socket() : token() {}

std::uint16_t Socket::get_local_port() {
	sockaddr_in localAddr{};
	int addrLen = sizeof(localAddr);

	int result = getsockname(held_socket, reinterpret_cast<sockaddr*>(&localAddr), &addrLen);
	check_socket_error(result);

	// Convert from network byte order (big-endian) to host byte order
	return ntohs(localAddr.sin_port);
}

bool Socket::Send(std::span<char> data) {
	size_t total_sent = 0;
	size_t bytes_to_send = data.size();
	while (total_sent < bytes_to_send) {
		size_t bytes_sent = send(held_socket, data.data() + total_sent, static_cast<int>(bytes_to_send - total_sent), 0);
		check_socket_error(bytes_sent);
		total_sent += bytes_sent;
	}

	return true;
}

int Socket::Select(int timeout_usec) {
	// Setup readset.
	fd_set readSet;
	FD_ZERO(&readSet);
	FD_SET(held_socket, &readSet);

	// Set timeout
	timeout.tv_sec = 0;
	timeout.tv_usec = timeout_usec;

	int bytes_to_read = select(0, &readSet, nullptr, nullptr, &timeout);
	check_socket_error(bytes_to_read);

	return bytes_to_read;
}

std::optional<std::vector<char>> Socket::Receive() {
	int bytes_received = recv(held_socket, input_buffer.data(), static_cast<int>(input_buffer.size()), 0);

	check_socket_error(bytes_received);

	if (bytes_received > 0) {
		return std::vector<char>(input_buffer.data(), input_buffer.data() + bytes_received);
	} else if (bytes_received == 0) {
		// Maybe this should throw. I'm not too sure.
		return std::nullopt;
	}
}

void Socket::check_socket_error(unsigned long long return_code) {
	if (return_code == INVALID_SOCKET) {
		int error_code = WSAGetLastError();
		std::string socket_code_readable = std::to_string(error_code);
		std::string error_text = "SocketError[" + socket_code_readable;

		SocketException except = SocketException(error_text);
		throw except;
	}
}

void Socket::cleanup_socket() { closesocket(held_socket); }

u_long nonBlocking = 1;
void Socket::SetNonBlocking() {
	// Set it as non-blocking
	check_socket_error(ioctlsocket(held_socket, FIONBIO, &nonBlocking));
}

} // namespace qlhs::net::sockets