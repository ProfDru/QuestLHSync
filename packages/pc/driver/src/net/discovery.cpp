#include "discovery.h"

#include <exception>
#include <system_error>
namespace qlhs::net {

/// @brief The message broadcasted periodically to find headsets.
const auto broadcast_message = std::to_array("QLHS?");

using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;

Discovery::Discovery(DiscoveryCallback callback) : on_discover_callback(std::move(callback)) {
	discovery_socket = init_socket(default_listener_port);
	worker_thread = std::thread(&Discovery::discover_loop, this);
}

void Discovery::on_packet_received(const std::string& data) { on_discover_callback(data); }

void Discovery::discover_loop() {
	while (running) {
		auto now = Clock::now();

		// Broadcast a message if it's time to do so
		if (last_broadcast < now + discover_frequency) {
			BroadcastMessage();
			last_broadcast = now;
		}

		// Listen for a new packet
		auto packet = recieve_packet();
		if (packet) {
			on_packet_received(*packet);
		}
	}
}

Discovery::~Discovery() {
	running = false;
	if (worker_thread.joinable())
		worker_thread.join();

	if (discovery_socket != INVALID_SOCKET)
		closesocket(discovery_socket);
	WSACleanup();
}

std::optional<std::string> Discovery::recieve_packet() {
	fd_set readSet;
	FD_ZERO(&readSet);
	FD_SET(discovery_socket, &readSet);

	// do the select, wait on it. if the result is less than 0 then it indicates
	// an error and we should throw. If it's 0 then we just timed out, so return
	// an empty optional.
	int result = select(0, &readSet, nullptr, nullptr, &timeout);

	if (result == 0)
		return std::nullopt;
	else if (result < 0) // Add a better message here!
		throw std::exception("Error during discovery select.");

	// Since select was positive, we have a discovery. Try to read it into our
	// input buffer.
	int received = recvfrom(discovery_socket, input_buffer.data(), static_cast<int>(input_buffer.size()), 0, nullptr, nullptr);
	if (received == SOCKET_ERROR)
		throw std::exception("Error receiving bytes during discovery.");

	// Copy the input buffer's text into a new string and return it
	return std::string(input_buffer.data(), received);
}

SOCKET Discovery::init_socket(int port) {
	// Initialize WSASockets. (maybe I can write a simple RAII wrapper for this...)
	WSADATA data{};
	int result = WSAStartup(MAKEWORD(2, 2), &data);
	if (result != 0) {
		throw std::system_error(result, std::system_category(), "WSAStartup");
	}

	SOCKET out_socket;
	try {
		// Get a socket from the OS
		out_socket = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
		if (out_socket == INVALID_SOCKET) {
			throw std::system_error(WSAGetLastError(), std::system_category(), "discovery socket");
		}

		// Set it as a broadcast socket
		BOOL broadcast = TRUE;
		if (setsockopt(out_socket, SOL_SOCKET, SO_BROADCAST, reinterpret_cast<const char*>(&broadcast), sizeof(broadcast)) ==
			SOCKET_ERROR) {
			throw std::system_error(WSAGetLastError(), std::system_category(), "discovery setsockopt");
		}

		// Set it as non-blocking
		u_long nonBlocking = 1;
		if (ioctlsocket(out_socket, FIONBIO, &nonBlocking) == SOCKET_ERROR) {
			throw std::system_error(WSAGetLastError(), std::system_category(), "discovery ioctlsocket");
		}

		// Bind it to all network interfaces
		sockaddr_in addresses{.sin_family = AF_INET, .sin_port = htons(port)};
		addresses.sin_addr.s_addr = htonl(INADDR_ANY);
		if (bind(out_socket, reinterpret_cast<sockaddr*>(&addresses), sizeof(addresses)) == SOCKET_ERROR) {
			throw std::system_error(WSAGetLastError(), std::system_category(), "discovery bind");
		}
		return out_socket;
	} catch (...) {
		// If we threw, make sure to close the socket!
		if (out_socket != INVALID_SOCKET)
			closesocket(out_socket);
		throw;
	}
}

void Discovery::BroadcastMessage() {
	sockaddr_in broadcast{};
	broadcast.sin_family = AF_INET;
	broadcast.sin_port = htons(port);
	broadcast.sin_addr.s_addr = INADDR_BROADCAST;

	// We have to do the -1 for the size since the message will include the null terminator, which it didn't used to.
	// It's annoying but I can't think of a better way to have this statically checked right now.
	int sent = sendto(discovery_socket, broadcast_message.data(), static_cast<int>(broadcast_message.size()) - 1, 0,
					  reinterpret_cast<const sockaddr*>(&broadcast), sizeof(broadcast));

	if (sent == SOCKET_ERROR)
		throw std::system_error(WSAGetLastError(), std::system_category(), "sending broadcast");
}

} // namespace qlhs::net