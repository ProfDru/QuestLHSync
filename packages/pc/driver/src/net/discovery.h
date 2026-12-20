#include <WinSock2.h>
#include <array>
#include <chrono>
#include <functional>
#include <optional>
#include <string>
#include <thread>

namespace qlhs::net {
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

	///@brief timeout settings. Fixed to 100ms for now.
	/// A longer time here means less stress on the cpu, but italso delays
	/// sending new broadcasts, and destroying this object.
	timeval timeout{.tv_sec = 0, .tv_usec = 100000};

	/// @brief Socket that's actively being used for discovery.
	SOCKET discovery_socket;

	/// @brief How long before sending a new broadcast message.
	std::chrono::milliseconds discover_frequency = std::chrono::milliseconds(500);

	/// @brief Port broadcasts are sent from, and responses are listened for on
	int port;

	/// @brief Input buffer for the udp socket.
	std::array<char, 2048> input_buffer;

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

	/// @brief Main discovery loop to look for connections
	void discover_loop();

	/// @brief Setup the internal socket
	/// @param port Port to open the socket on
	SOCKET init_socket(int port);
};

/// @brief Start a new Discovery Instance
/// @return
Discovery StartListening();
} // namespace qlhs::net