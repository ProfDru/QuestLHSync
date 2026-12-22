#include "discovery.h"

#include <system_error>
namespace qlhs::session {

/// @brief The message broadcasted periodically to find headsets.
const auto broadcast_message = std::to_array("QLHS?");

using Clock = std::chrono::steady_clock;
using namespace std::chrono_literals;

Discovery::Discovery(DiscoveryCallback callback) : on_discover_callback(std::move(callback)), socket() {
	socket.SetBroadcast();
	socket.BindToAllNetworkInterfaces(default_listener_port);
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

std::optional<std::string> Discovery::recieve_packet() {
	if (!socket.Select(100)) {
		return std::nullopt;
	}

	auto char_arr = socket.Receive();
	if (!char_arr) {
		return std::nullopt;
	}

	return std::string(char_arr->begin(), char_arr->end());
}

Discovery::~Discovery() {
	running = false;
	if (worker_thread.joinable())
		worker_thread.join();
}

void Discovery::BroadcastMessage() {
	std::span<const char> send_span = std::span(broadcast_message.data(), broadcast_message.data() + broadcast_message.size() - 1);
	socket.BroadcastMessage(send_span);
}

} // namespace qlhs::session