namespace qlhs::net::sockets {
/// @brief Manages the WSA reference counter thing.
class WSAToken {
  public:
	WSAToken();
	~WSAToken();
};
} // namespace qlhs::net::sockets