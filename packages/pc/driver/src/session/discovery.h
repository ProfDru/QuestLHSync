#include "headset_info.h"
#include "net/sockets/udpsocket.h"

#include <chrono>
#include <functional>
#include <optional>
#include <string>
#include <thread>

namespace qlhs::session {
static const int default_listener_port = 47281;
using DiscoveryCallback = std::function<void(const std::string&)>;

/// @brief Discovers new connections to QLHS.
/// As long as this is alive, it will periodically send out broadcasts and
/// listen for any responses.
class Discovery {
  public:
	/// @brief Create a new discovery instance, starting its thread.
	/// @param callback The callback executed when a new connection is discovered
	explicit Discovery(DiscoveryCallback callback);

	/// @brief Cleanup all the resources this was using.
	~Discovery();

  private:
	/// @brief When set to false, worker thread should close.
	bool running = true;

	/// @brief Time of the last broadcasted packet
	std::chrono::steady_clock::time_point last_broadcast;

	/// @brief Discovers new UDP Connections
	std::thread worker_thread;

	/// @brief The socket for broadcasting
	net::sockets::UDPSocket socket;

	/// @brief How long before sending a new broadcast message.
	std::chrono::milliseconds discover_frequency = std::chrono::milliseconds(500);

	/// @brief Port broadcasts are sent from, and responses are listened for on
	int port;

	/// @brief The function called on discovery
	DiscoveryCallback on_discover_callback;

	/// @brief Send a broadcast containing QLHS's unique identifier
	/// This used to get a set of all hosts then send a message to them, but
	/// now it only sends one message to INADDR_BROADCAST. This might not
	/// be enough.
	void BroadcastMessage();

	///@brief Try to receive a packet from the current socket
	///@returns The packet, if any
	std::optional<std::string> recieve_packet();

	///@brief Executed when a new connection is found
	///@param data Data to be sent to the callback function
	void on_packet_received(const std::string& data);

	/// @brief Parse a response from a potential headset
	/// @param data
	/// @return HeadsetInfo if we could parse, nullopt otherwise
	std::optional<HeadsetInfo> parse_response(const std::string& data);

	/// @brief Main discovery loop to look for connections
	void discover_loop();
};

} // namespace qlhs::session