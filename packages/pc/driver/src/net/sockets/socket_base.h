#pragma once
#include "wsatoken.h"

#include <WinSock2.h>
#include <array>
#include <cstdint>
#include <memory>
#include <optional>
#include <span>
#include <string>
#include <vector>

namespace qlhs::net::sockets {
class Socket {
  public:
	/// @brief Start a new TCP socket
	Socket(const Socket&) = delete;
	Socket& operator=(const Socket&) = delete;

	/// @brief  Send data through the TCP socket
	/// @param data Data to send
	/// @return True if it worked, false if it didn't
	bool Send(std::span<char> data);

	/// @brief Get bytes from this socket
	/// This is non-blocking.
	/// @return The data received, or nullopt if nothing was found.
	std::optional<std::vector<char>> Receive();

	/// @brief Sets this socket to be non-blocking
	void SetNonBlocking();

	/// @brief Determine if this socket has any bytes that are ready to be read
	/// @param timeout_usec How long to wait for timeout in milliseconds.
	/// @return The amount of bytes that are waiting to be read, or 0 if none.
	int Select(int timeout_usec = 100);

  protected:
	Socket();

	/// @brief Tracks how long we should wait until timeout.
	timeval timeout{};

	/// @brief Our internal input buffer.
	std::array<char, 4096> input_buffer;

	/// @brief  Socket owned by this.
	SOCKET held_socket = INVALID_SOCKET;

	/// @brief Cached port of this socket.
	std::optional<std::uint16_t> port;

	/// @brief Gets the port from the socket.
	/// Part of the init process. Cached in port.
	/// @return
	std::uint16_t get_local_port();

	/// @brief Handles the WSA connection for the socket
	std::unique_ptr<WSAToken> token;

	/// @brief Check if something returned an error..
	/// @param error_code
	void check_socket_error(unsigned long long error_code);

	virtual void obtain_socket();
	virtual void cleanup_socket();
};

struct SocketException : public std::exception {
  public:
	SocketException(std::string msg) : message(msg) {}
	inline const char* what() const throw() { return message.c_str(); }

  protected:
	std::string message;
};

} // namespace qlhs::net::sockets