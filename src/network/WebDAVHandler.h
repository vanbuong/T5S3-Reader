#pragma once

#include <HalStorage.h>
#include <WebServer.h>

class WebDAVHandler : public RequestHandler {
 public:
  // RequestHandler interface
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  using UriArg = const String&;
  // The server only calls these overloads now, and the base versions return false instead of forwarding.
  bool canHandle(WebServer& server, HTTPMethod method, UriArg uri) override { return canHandle(method, uri); }
  bool canRaw(WebServer& server, UriArg uri) override { return canRaw(uri); }
#else
  using UriArg = String;
#endif
  bool canHandle(HTTPMethod method, UriArg uri) override;
  bool canRaw(UriArg uri) override;
  void raw(WebServer& server, UriArg uri, HTTPRaw& raw) override;
  bool handle(WebServer& server, HTTPMethod method, UriArg uri) override;

 private:
  // PUT streaming state (raw() is called in chunks)
  FsFile _putFile;
  String _putPath;
  bool _putOk = false;
  bool _putExisted = false;

  // WebDAV method handlers
  void handleOptions(WebServer& s);
  void handlePropfind(WebServer& s);
  void handleGet(WebServer& s);
  void handleHead(WebServer& s);
  void handlePut(WebServer& s);
  void handleDelete(WebServer& s);
  void handleMkcol(WebServer& s);
  void handleMove(WebServer& s);
  void handleCopy(WebServer& s);
  void handleLock(WebServer& s);
  void handleUnlock(WebServer& s);

  // Utilities
  String getRequestPath(WebServer& s) const;
  String getDestinationPath(WebServer& s) const;
  void urlEncodePath(const String& path, String& out) const;
  bool isProtectedPath(const String& path) const;
  int getDepth(WebServer& s) const;
  bool getOverwrite(WebServer& s) const;
  void clearEpubCacheIfNeeded(const String& path) const;
  void sendPropEntry(WebServer& s, const String& href, bool isDir, size_t size, const String& lastModified) const;
  String getMimeType(const String& path) const;
};
