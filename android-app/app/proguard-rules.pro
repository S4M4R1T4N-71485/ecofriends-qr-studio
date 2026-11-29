# Keep ZXing QR encoder classes intact under R8 minification
-keep class com.google.zxing.** { *; }
-dontwarn com.google.zxing.**
