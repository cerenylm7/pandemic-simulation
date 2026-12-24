# Mobile client

Flutter app for the API in this repository. It is developed and tested on Android.

```
flutter run                                              # Android emulator
flutter run --dart-define=API_URL=http://<computer-ip>:8000   # phone on the same network
```

For a phone, start the API with `uv run pandemic-sim serve --host 0.0.0.0`.
