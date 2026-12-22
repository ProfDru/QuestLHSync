#include "wsatoken.h"

#include <WinSock2.h>
#include <system_error>

namespace qlhs::net::sockets {
WSAToken::WSAToken() {
	WSADATA data{};
	int result = WSAStartup(MAKEWORD(2, 2), &data);
	if (result != 0) {
		throw std::system_error(result, std::system_category(), "WSAStartup");
	}
}

WSAToken::~WSAToken() { WSACleanup(); }
} // namespace qlhs::net::sockets