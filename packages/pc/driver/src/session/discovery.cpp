#include "discovery.h"

#include <algorithm>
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

std::optional<HeadsetInfo> Discovery::parse_response(const std::string& data) {
	std::string header;
	std::string port;

	// Our input is plaintext delimited by whitespace (for now) so we can pull
	// everything we need need out by utilizing a string stream. No I don't know
	// how fast this is, but it should be much safer.
	std::istringstream stream{data};
	HeadsetInfo response;
	if (!(stream >> header >> response.version >> response.serial >> port))
		return std::nullopt;

	// If it doesn't have the QLHS header, exit early.
	if (header != "QLHS")
		return std::nullopt;

	// Try to convert port text to an integer
	const auto from_chars_result = std::from_chars(port.data(), port.data() + port.size(), response.port);
	if (from_chars_result.ec != std::errc{} || from_chars_result.ptr != port.data() + port.size())
		return std::nullopt;
	if (response.port == 0)
		return std::nullopt;

	// The model is optional, so don't fail if it doesn't work out
	stream >> response.model;

	// In the original code, the model's underscores are replaced with spaces
	// so do that here too.
	std::ranges::replace(response.model, '_', ' ');

	return response;
}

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

	// Need to swap this out for receive from so I can grab the IP too.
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