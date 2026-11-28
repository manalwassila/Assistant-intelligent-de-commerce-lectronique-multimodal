"""Insert missing demo catalog rows; optional metadata refresh only updates sources/images."""

import argparse
from decimal import Decimal

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import Category, Product

CATEGORIES = {
    "Laptops": "Portable computers for work, study, and play.",
    "Smartphones": "Everyday phones for photography, communication, and entertainment.",
    "Headphones": "Wireless and wired audio for travel, work, and listening.",
    "Smartwatches": "Wearable devices for notifications, fitness, and everyday tracking.",
    "Tablets": "Portable touch-screen devices for reading, media, and productivity.",
    "Accessories": "Useful add-ons for charging, connectivity, and device protection.",
}

_rows = [
    ("Laptops", "MacBook Air 13-inch M5", "Apple", 15999, 4.7, 5, "Current thin-and-light MacBook for study, everyday work, and on-device AI workflows.", {"processor": "Apple M5", "ram_gb": 16, "storage_gb": 512, "screen_inches": 13.6, "gpu": "Apple GPU", "battery_hours": 18, "advantages": ["Fanless portable design", "Wi-Fi 7 and Bluetooth 6"], "disadvantages": ["Limited ports", "Memory is not user-upgradeable"]}),
    ("Laptops", "MacBook Pro 14-inch M5 Pro", "Apple", 29999, 4.8, 3, "Professional laptop with M5 Pro performance for demanding creative and development work.", {"processor": "Apple M5 Pro", "ram_gb": 24, "storage_gb": 1000, "screen_inches": 14.2, "gpu": "Apple GPU with Neural Accelerators", "advantages": ["High sustained performance", "1 TB starting storage"], "disadvantages": ["High price", "Heavier than MacBook Air"]}),
    ("Laptops", "MacBook Neo 13-inch", "Apple", 6499, 4.5, 6, "Apple's more affordable 13-inch laptop for everyday tasks, study, and browsing.", {"processor": "Apple A18 Pro", "ram_gb": 8, "storage_gb": 256, "screen_inches": 13, "battery_hours": 16, "advantages": ["Lightweight aluminum design", "Affordable entry to macOS"], "disadvantages": ["Fewer ports than MacBook Air", "Less memory than Pro models"]}),
    ("Smartphones", "iPhone 18 Pro", "Apple", 15999, 4.8, 5, "Latest Pro iPhone with a variable-aperture 48 MP main camera and A20 Pro chip.", {"processor": "Apple A20 Pro", "storage_gb": 256, "screen_inches": 6.3, "camera_mp": 48, "os": "iOS 27", "available_colors": ["Black", "Silver", "Glacier", "Burgundy"], "advantages": ["Variable-aperture main camera", "A20 Pro performance"], "disadvantages": ["Premium price", "Charging adapter sold separately"]}),
    ("Smartphones", "iPhone 18 Pro Max", "Apple", 17999, 4.8, 4, "Large-screen Pro iPhone with Apple's latest camera, A20 Pro performance, and extended battery design.", {"processor": "Apple A20 Pro", "storage_gb": 256, "screen_inches": 6.9, "camera_mp": 48, "os": "iOS 27", "available_colors": ["Black", "Silver", "Glacier", "Burgundy"], "advantages": ["Large display", "Variable-aperture main camera"], "disadvantages": ["Premium price", "Large size"]}),
    ("Smartphones", "Galaxy S26 Ultra", "Samsung", 16999, 4.8, 5, "Samsung flagship with a 200 MP main camera, S Pen, and large adaptive AMOLED display.", {"processor": "Snapdragon 8 Elite Gen 5 for Galaxy", "ram_gb": 12, "storage_gb": 256, "screen_inches": 6.9, "camera_mp": 200, "battery_mah": 5000, "os": "Android", "advantages": ["200 MP main camera", "Built-in S Pen"], "disadvantages": ["Large body", "Premium price"]}),
    ("Smartphones", "Galaxy Z Fold8 Ultra", "Samsung", 27999, 4.7, 2, "Premium foldable phone with an 8-inch inner screen and multitasking-focused design.", {"processor": "Snapdragon 8 Elite Gen 5 for Galaxy", "ram_gb": 12, "storage_gb": 256, "screen_inches": 8, "camera_mp": 200, "battery_mah": 5000, "os": "Android", "advantages": ["Large foldable display", "200 MP rear camera"], "disadvantages": ["Very high price", "Thicker than a regular phone"]}),
    ("Smartphones", "Galaxy Z Flip8", "Samsung", 14999, 4.6, 3, "Compact foldable phone with a large main screen and a useful external FlexWindow.", {"processor": "Samsung Exynos 2600", "ram_gb": 12, "storage_gb": 256, "screen_inches": 6.9, "camera_mp": 50, "battery_mah": 4300, "os": "Android", "advantages": ["Folds into a compact form", "Hands-free camera angles"], "disadvantages": ["Battery is smaller than slab flagships", "Fold crease is visible"]}),
    ("Smartphones", "Pixel 11 Pro XL", "Google", 12999, 4.7, 3, "Google's large premium Android phone with Tensor G6 and a 50 MP triple-camera system.", {"processor": "Google Tensor G6", "ram_gb": 16, "storage_gb": 256, "screen_inches": 6.8, "camera_mp": 50, "battery_mah": 5115, "os": "Android 17", "advantages": ["50 MP triple rear camera", "Seven years of updates"], "disadvantages": ["Large size", "Some AI features require internet access"]}),
    ("Smartphones", "Galaxy A57 5G", "Samsung", 5299, 4.5, 8, "Current mid-range Galaxy phone with a 50 MP camera, 5,000 mAh battery, and long software support.", {"ram_gb": 8, "storage_gb": 256, "screen_inches": 6.7, "camera_mp": 50, "battery_mah": 5000, "advantages": ["IP68 water resistance", "Up to six Android and One UI upgrades"], "disadvantages": ["Charging adapter sold separately", "No telephoto camera"]}),
    ("Smartphones", "iPhone 17e", "Apple", 7999, 4.5, 6, "More affordable current iPhone with A19 performance, MagSafe, and 256 GB base storage.", {"processor": "Apple A19", "storage_gb": 256, "screen_inches": 6.1, "camera_mp": 48, "os": "iOS 26", "advantages": ["256 GB starting storage", "MagSafe wireless charging"], "disadvantages": ["Single rear camera", "No high-refresh display"]}),
    ("Smartphones", "Galaxy A37 5G", "Samsung", 3999, 4.4, 9, "Accessible 5G Galaxy phone with a 50 MP camera and Samsung's latest everyday AI features.", {"ram_gb": 8, "storage_gb": 128, "screen_inches": 6.7, "camera_mp": 50, "battery_mah": 5000, "os": "Android 16", "advantages": ["50 MP main camera", "Long software support"], "disadvantages": ["Mid-range performance", "Charging adapter sold separately"]}),
    ("Headphones", "WH-1000XM6", "Sony", 4999, 4.8, 4, "Sony's flagship wireless over-ear headphones with adaptive noise cancelling and multipoint Bluetooth.", {"type": "Over-ear", "noise_cancellation": "Adaptive ANC", "battery_hours": 30, "connection": "Bluetooth, USB-C, 3.5 mm", "advantages": ["Excellent adaptive noise cancelling", "Foldable design"], "disadvantages": ["Premium price", "Sound profile benefits from app tuning"]}),
    ("Headphones", "QuietComfort Ultra Headphones 2nd Gen", "Bose", 4499, 4.7, 3, "Bose premium wireless headphones with immersive audio, noise cancelling, and USB-C lossless audio.", {"type": "Over-ear", "noise_cancellation": "Adaptive ANC", "battery_hours": 30, "connection": "Bluetooth 5.4, USB-C, 2.5 mm audio", "advantages": ["Comfortable fit", "USB-C lossless audio"], "disadvantages": ["Premium price", "Immersive audio reduces battery life"]}),
    ("Headphones", "Galaxy Buds4 Pro", "Samsung", 2299, 4.6, 7, "Samsung's premium earbuds with hi-fi sound, adaptive ANC, and hands-free Galaxy controls.", {"type": "In-ear", "noise_cancellation": "Adaptive ANC", "connection": "Bluetooth", "advantages": ["Enhanced adaptive equalizer", "Hands-free Galaxy AI controls"], "disadvantages": ["Best integration is with Galaxy devices", "In-ear fit is not for everyone"]}),
    ("Headphones", "AirPods 5", "Apple", 1999, 4.6, 7, "Open-ear Apple earbuds with active noise cancellation, Adaptive Audio, and Live Translation support.", {"type": "Open-ear", "noise_cancellation": "Active Noise Cancellation", "connection": "Bluetooth, USB-C wireless charging case", "advantages": ["ANC in an open-ear design", "Apple device integration"], "disadvantages": ["Best features are Apple-centric", "Open fit may not suit every listener"]}),
    ("Smartwatches", "Apple Watch Series 12", "Apple", 5499, 4.7, 4, "Latest Apple Watch with updated health sensing, readiness insights, and S11 chip.", {"display": "Always-On Retina OLED", "processor": "Apple S11", "gps": True, "water_resistance": "50 m", "advantages": ["Advanced heart-rate and HRV sensing", "Strong iPhone integration"], "disadvantages": ["iPhone required", "Daily charging for many users"]}),
    ("Smartwatches", "Galaxy Watch9 44 mm", "Samsung", 3499, 4.6, 5, "Current Samsung smartwatch with bright Super AMOLED display, health sensors, and Wear OS 7.", {"display": "1.47-inch Super AMOLED", "processor": "Qualcomm SDW6100", "battery_mah": 445, "gps": True, "water_resistance": "5 ATM, IP68", "advantages": ["Bright always-on display", "Dual-frequency GPS"], "disadvantages": ["Android phone required", "Daily charging for heavy use"]}),
    ("Smartwatches", "Galaxy Watch Ultra2", "Samsung", 5999, 4.7, 3, "Rugged premium Samsung watch with dual-frequency GPS and a long-lasting 800 mAh battery.", {"display": "1.52-inch Super AMOLED", "processor": "Qualcomm SDW6100", "battery_mah": 800, "gps": True, "water_resistance": "10 ATM, IP69K", "advantages": ["Rugged titanium construction", "Longer battery capacity"], "disadvantages": ["Large 47 mm size", "Android phone required"]}),
    ("Tablets", "Galaxy Tab S11 Ultra", "Samsung", 12499, 4.7, 3, "Large premium Android tablet with a 14.6-inch AMOLED display and included S Pen.", {"processor": "MediaTek Dimensity 9400+", "ram_gb": 12, "storage_gb": 256, "screen_inches": 14.6, "camera_mp": 13, "os": "Android 16", "advantages": ["120 Hz Dynamic AMOLED 2X", "S Pen included"], "disadvantages": ["Large and less portable", "Premium price"]}),
    ("Tablets", "iPad Air 11-inch M4", "Apple", 8999, 4.7, 5, "Portable M4 iPad with 12 GB unified memory, Wi-Fi 7, and Apple Pencil Pro support.", {"processor": "Apple M4", "ram_gb": 12, "storage_gb": 128, "screen_inches": 10.86, "os": "iPadOS 26", "advantages": ["Fast M4 performance", "Supports Apple Pencil Pro"], "disadvantages": ["Accessories sold separately", "Base storage is 128 GB"]}),
    ("Laptops", "Aspire 5 A515", "Acer", 7499, 4.4, 8, "Balanced everyday laptop with a sharp Full HD display and ample ports.", {"processor": "Intel Core i5-1235U", "ram_gb": 16, "storage_gb": 512, "screen_inches": 15.6, "gpu": "Intel Iris Xe", "battery_hours": 8, "advantages": ["16 GB memory", "512 GB SSD"], "disadvantages": ["Integrated graphics"]}),
    ("Laptops", "IdeaPad Slim 5 14", "Lenovo", 8299, 4.6, 6, "Lightweight productivity laptop with a vivid OLED panel and efficient processor.", {"processor": "AMD Ryzen 7 7730U", "ram_gb": 16, "storage_gb": 512, "screen_inches": 14, "gpu": "Radeon Graphics", "battery_hours": 10, "advantages": ["Portable 14-inch build", "OLED display"], "disadvantages": ["Memory is not user-upgradeable"]}),
    ("Laptops", "Pavilion 15-eg", "HP", 8999, 4.3, 5, "Versatile home and study laptop with a comfortable keyboard and Wi-Fi 6.", {"processor": "Intel Core i5-1335U", "ram_gb": 16, "storage_gb": 512, "screen_inches": 15.6, "gpu": "Intel Iris Xe", "battery_hours": 8, "advantages": ["Comfortable keyboard", "Full HD screen"], "disadvantages": ["Average integrated graphics"]}),
    ("Laptops", "Vostro 3520", "Dell", 6999, 4.2, 7, "Straightforward office notebook with a numeric keypad and upgrade-friendly design.", {"processor": "Intel Core i5-1235U", "ram_gb": 16, "storage_gb": 512, "screen_inches": 15.6, "gpu": "Intel Iris Xe", "battery_hours": 7, "advantages": ["Numeric keypad", "Business-friendly ports"], "disadvantages": ["Entry-level display brightness"]}),
    ("Laptops", "TUF Gaming F15", "ASUS", 11999, 4.7, 3, "Performance laptop with dedicated graphics for games and GPU-accelerated work.", {"processor": "Intel Core i7-12700H", "ram_gb": 16, "storage_gb": 512, "screen_inches": 15.6, "gpu": "NVIDIA GeForce RTX 4050", "battery_hours": 5, "advantages": ["Dedicated RTX graphics", "High-refresh display"], "disadvantages": ["Heavier chassis", "Shorter battery life"]}),
    ("Smartphones", "Galaxy A55 5G", "Samsung", 4299, 4.6, 12, "Mid-range 5G phone with a stabilized main camera and large AMOLED display.", {"processor": "Exynos 1480", "ram_gb": 8, "storage_gb": 256, "screen_inches": 6.6, "camera_mp": 50, "battery_mah": 5000, "os": "Android", "advantages": ["OIS main camera", "5000 mAh battery"], "disadvantages": ["Charging adapter sold separately"]}),
    ("Smartphones", "Redmi Note 13 Pro", "Xiaomi", 3499, 4.5, 10, "Feature-rich AMOLED phone with a high-resolution main camera and fast charging.", {"processor": "Snapdragon 7s Gen 2", "ram_gb": 8, "storage_gb": 256, "screen_inches": 6.67, "camera_mp": 200, "battery_mah": 5100, "os": "Android", "advantages": ["200 MP main sensor", "5100 mAh battery"], "disadvantages": ["Large camera bump"]}),
    ("Smartphones", "Pixel 8a", "Google", 5299, 4.7, 4, "Compact Android phone with Google's computational photography and long update support.", {"processor": "Google Tensor G3", "ram_gb": 8, "storage_gb": 128, "screen_inches": 6.1, "camera_mp": 64, "battery_mah": 4492, "os": "Android", "advantages": ["Strong computational photography", "Compact size"], "disadvantages": ["128 GB storage", "Slower charging"]}),
    ("Smartphones", "iPhone 13", "Apple", 7499, 4.6, 5, "Reliable iOS phone with a dual-camera system and bright OLED display.", {"processor": "Apple A15 Bionic", "ram_gb": 4, "storage_gb": 128, "screen_inches": 6.1, "camera_mp": 12, "battery_mah": 3240, "os": "iOS", "advantages": ["Long software support", "Consistent video quality"], "disadvantages": ["Limited base storage", "Lightning connector"]}),
    ("Smartphones", "Galaxy A25 5G", "Samsung", 2799, 4.3, 9, "Affordable 5G phone with a smooth AMOLED display and dependable battery capacity.", {"processor": "Exynos 1280", "ram_gb": 6, "storage_gb": 128, "screen_inches": 6.5, "camera_mp": 50, "battery_mah": 5000, "os": "Android", "advantages": ["5000 mAh battery", "120 Hz AMOLED"], "disadvantages": ["Plastic construction"]}),
    ("Headphones", "WH-1000XM5", "Sony", 3799, 4.8, 4, "Premium over-ear wireless headphones with adaptive noise cancellation.", {"type": "Over-ear", "noise_cancellation": "Adaptive ANC", "battery_hours": 30, "connection": "Bluetooth 5.2, 3.5 mm", "advantages": ["Excellent noise cancellation", "30-hour battery"], "disadvantages": ["Premium price", "Non-folding design"]}),
    ("Headphones", "QuietComfort 45", "Bose", 3299, 4.7, 3, "Comfort-focused wireless headphones with active noise cancellation for commuting.", {"type": "Over-ear", "noise_cancellation": "ANC", "battery_hours": 24, "connection": "Bluetooth 5.1, 3.5 mm", "advantages": ["Comfortable for long sessions", "Clear ANC"], "disadvantages": ["No water resistance"]}),
    ("Headphones", "Tune 770NC", "JBL", 1399, 4.4, 8, "Foldable Bluetooth headphones with adaptive noise cancellation and a long rated battery.", {"type": "Over-ear", "noise_cancellation": "Adaptive ANC", "battery_hours": 70, "connection": "Bluetooth 5.3, 3.5 mm", "advantages": ["Long battery life", "Foldable design"], "disadvantages": ["Bass-forward sound profile"]}),
    ("Headphones", "Soundcore Q30", "Anker", 899, 4.3, 11, "Value-focused wireless headphones with multiple noise-cancellation modes.", {"type": "Over-ear", "noise_cancellation": "Hybrid ANC", "battery_hours": 40, "connection": "Bluetooth 5.0, 3.5 mm", "advantages": ["Strong value", "40-hour battery"], "disadvantages": ["ANC is less effective against voices"]}),
    ("Headphones", "AirPods Pro 2", "Apple", 2699, 4.8, 6, "Compact true wireless earbuds with active noise cancellation and Apple device integration.", {"type": "In-ear", "noise_cancellation": "ANC", "battery_hours": 6, "connection": "Bluetooth, USB-C case", "advantages": ["Compact case", "Seamless Apple pairing"], "disadvantages": ["Best features are Apple-centric"]}),
    ("Smartwatches", "Galaxy Watch6 44 mm", "Samsung", 2299, 4.5, 6, "Bright AMOLED smartwatch with GPS, health features, and Wear OS apps.", {"display": "1.5-inch AMOLED", "battery_days": 1.5, "gps": True, "water_resistance": "5 ATM", "advantages": ["Bright display", "On-device apps"], "disadvantages": ["Daily charging for heavy use"]}),
    ("Smartwatches", "Watch SE 2", "Apple", 2799, 4.6, 5, "Accessible Apple Watch with core activity tracking and crash detection.", {"display": "Retina OLED", "battery_days": 1, "gps": True, "water_resistance": "50 m", "advantages": ["Strong iPhone integration", "Accurate activity tracking"], "disadvantages": ["iPhone required", "Daily charging"]}),
    ("Smartwatches", "Redmi Watch 4", "Xiaomi", 899, 4.4, 10, "Affordable large-display wearable with built-in GPS and extended battery life.", {"display": "1.97-inch AMOLED", "battery_days": 20, "gps": True, "water_resistance": "5 ATM", "advantages": ["Long battery life", "Built-in GPS"], "disadvantages": ["Fewer third-party apps"]}),
    ("Smartwatches", "Forerunner 255", "Garmin", 3299, 4.7, 4, "Running-focused multisport watch with accurate GPS and training metrics.", {"display": "MIP transflective", "battery_days": 14, "gps": True, "water_resistance": "5 ATM", "advantages": ["Advanced training data", "Long GPS use"], "disadvantages": ["Less polished smart features"]}),
    ("Smartwatches", "Watch Fit 3", "Huawei", 1299, 4.4, 8, "Slim fitness smartwatch with a clear AMOLED display and practical health tracking.", {"display": "1.82-inch AMOLED", "battery_days": 10, "gps": True, "water_resistance": "5 ATM", "advantages": ["Lightweight", "Long battery life"], "disadvantages": ["Limited app ecosystem"]}),
    ("Tablets", "iPad 10th Gen", "Apple", 4999, 4.7, 6, "Versatile tablet for reading, video, notes, and everyday iPadOS apps.", {"processor": "Apple A14 Bionic", "ram_gb": 4, "storage_gb": 64, "screen_inches": 10.9, "battery_mah": 7600, "os": "iPadOS", "advantages": ["Large app ecosystem", "Bright display"], "disadvantages": ["64 GB base storage"]}),
    ("Tablets", "Galaxy Tab S9 FE", "Samsung", 5799, 4.6, 4, "Water-resistant Android tablet supplied with an S Pen for notes and sketching.", {"processor": "Exynos 1380", "ram_gb": 8, "storage_gb": 128, "screen_inches": 10.9, "battery_mah": 8000, "os": "Android", "advantages": ["S Pen included", "IP68-rated body"], "disadvantages": ["LCD rather than OLED"]}),
    ("Tablets", "Redmi Pad SE", "Xiaomi", 1699, 4.3, 9, "Budget tablet with a large screen and quad speakers for media playback.", {"processor": "Snapdragon 680", "ram_gb": 6, "storage_gb": 128, "screen_inches": 11, "battery_mah": 8000, "os": "Android", "advantages": ["Affordable large display", "Quad speakers"], "disadvantages": ["Entry-level processor"]}),
    ("Tablets", "MatePad 11.5", "Huawei", 3699, 4.4, 5, "Slim tablet with a high refresh-rate display for media and note taking.", {"processor": "Snapdragon 7 Gen 1", "ram_gb": 8, "storage_gb": 128, "screen_inches": 11.5, "battery_mah": 7700, "os": "HarmonyOS", "advantages": ["120 Hz display", "Thin metal body"], "disadvantages": ["Google services are limited"]}),
    ("Tablets", "Lenovo Tab P12", "Lenovo", 3999, 4.5, 4, "Large-format Android tablet with a sharp 3K-class panel for reading and video.", {"processor": "MediaTek Dimensity 7050", "ram_gb": 8, "storage_gb": 128, "screen_inches": 12.7, "battery_mah": 10200, "os": "Android", "advantages": ["Large 12.7-inch display", "Included pen in some bundles"], "disadvantages": ["Less portable than compact tablets"]}),
    ("Accessories", "65W GaN Charger", "Anker", 499, 4.7, 18, "Compact USB-C charger with Power Delivery for compatible phones, tablets, and laptops.", {"power_w": 65, "ports": "2 USB-C, 1 USB-A", "compatibility": "USB-C PD devices", "advantages": ["Three charging ports", "Compact GaN design"], "disadvantages": ["Cable sold separately"]}),
    ("Accessories", "MX Master 3S", "Logitech", 1099, 4.8, 8, "Ergonomic wireless mouse with quiet clicks and a high-precision sensor.", {"connection": "Bluetooth, Logi Bolt", "dpi": 8000, "battery_days": 70, "compatibility": "Windows, macOS, Linux", "advantages": ["Comfortable ergonomic shape", "Quiet clicks"], "disadvantages": ["Designed for right-handed use"]}),
    ("Accessories", "T7 Shield 1TB", "Samsung", 1499, 4.7, 7, "Portable USB-C SSD with a rugged exterior for everyday file transfers.", {"storage_gb": 1000, "interface": "USB 3.2 Gen 2", "speed_mbps": 1050, "compatibility": "USB-C computers and phones", "advantages": ["Rugged enclosure", "Fast portable storage"], "disadvantages": ["Real speeds depend on host device"]}),
    ("Accessories", "PowerCore 20K", "Anker", 399, 4.4, 14, "High-capacity power bank for extending phone and tablet use while travelling.", {"capacity_mah": 20000, "power_w": 22.5, "ports": "2 USB-A, 1 USB-C", "compatibility": "USB-powered devices", "advantages": ["High capacity", "Multiple output ports"], "disadvantages": ["Heavier than slim power banks"]}),
    ("Accessories", "WH-CH520", "Sony", 499, 4.3, 16, "Lightweight on-ear Bluetooth headphones with multi-point pairing and long battery life.", {"type": "On-ear", "battery_hours": 50, "connection": "Bluetooth 5.2", "compatibility": "Bluetooth audio devices", "advantages": ["Long battery life", "Multi-point connection"], "disadvantages": ["No active noise cancellation"]}),
]

IMAGE_BY_CATEGORY = {
    "Laptops": "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?auto=format&fit=crop&w=900&q=80",
    "Smartphones": "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?auto=format&fit=crop&w=900&q=80",
    "Headphones": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=80",
    "Smartwatches": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=80",
    "Tablets": "https://images.unsplash.com/photo-1544244015-0df4b3ffc6b0?auto=format&fit=crop&w=900&q=80",
    "Accessories": "https://images.unsplash.com/photo-1583394838336-acd977736f90?auto=format&fit=crop&w=900&q=80",
}

# Manufacturer newsroom/product assets with their source pages. Remaining legacy
# demo products keep a neutral category illustration until a verified product
# image is available. These URLs are never used to update price or specifications.
PRODUCT_MEDIA = {
    "iPhone 18 Pro": ("https://www.apple.com/newsroom/images/2026/09/apple-debuts-iphone-18-pro-and-iphone-18-pro-max/article/Apple-iPhone-18-Pro-color-lineup-260909_big.jpg.large.jpg", "https://www.apple.com/newsroom/2026/09/apple-debuts-iphone-18-pro-and-iphone-18-pro-max/"),
    "iPhone 18 Pro Max": ("https://www.apple.com/newsroom/images/2026/09/apple-debuts-iphone-18-pro-and-iphone-18-pro-max/article/Apple-iPhone-18-Pro-color-lineup-260909_big.jpg.large.jpg", "https://www.apple.com/newsroom/2026/09/apple-debuts-iphone-18-pro-and-iphone-18-pro-max/"),
    "Galaxy S26 Ultra": ("https://img.global.news.samsung.com/global/wp-content/uploads/2026/02/26031538/Samsung-Mobile-Galaxy-Unpacked-2026-Galaxy-S26-Series-Launch_main1.jpg", "https://news.samsung.com/global/samsung-unveils-galaxy-s26-series-the-most-intuitive-galaxy-ai-phone-yet"),
    "Galaxy Z Fold8 Ultra": ("https://img.global.news.samsung.com/global/wp-content/uploads/2026/07/22215435/Samsung-Mobile-Galaxy-Unpacked-July-2026-Galaxy-Z-Fold8-Ultra-Galaxy-Z-Fold8-Galaxy-Z-Flip8-Launch_main1_F.jpg", "https://news.samsung.com/global/samsung-galaxy-z-fold8-ultra-fold8-and-flip8foldables-perfected-for-every-way-of-living"),
    "Galaxy Z Flip8": ("https://img.global.news.samsung.com/global/wp-content/uploads/2026/07/22215435/Samsung-Mobile-Galaxy-Unpacked-July-2026-Galaxy-Z-Fold8-Ultra-Galaxy-Z-Fold8-Galaxy-Z-Flip8-Launch_main1_F.jpg", "https://news.samsung.com/global/samsung-galaxy-z-fold8-ultra-fold8-and-flip8foldables-perfected-for-every-way-of-living"),
    "MacBook Air 13-inch M5": ("https://www.apple.com/newsroom/images/2026/03/apple-introduces-the-new-macbook-air-with-m5/article/Apple-MacBook-Air-hero-260303_big.jpg.large.jpg", "https://www.apple.com/newsroom/2026/03/apple-introduces-the-new-macbook-air-with-m5/"),
    "Galaxy Tab S11 Ultra": ("https://img.global.news.samsung.com/global/wp-content/uploads/2025/09/Samsung-Mobile-Galaxy-Tab-S11-series-Premium-Tablet-Galaxy-AI-DeX-One-UI-8_main1-F.jpg", "https://news.samsung.com/global/meet-samsung-galaxy-tab-s11-series-packing-everything-you-expect-from-a-premium-tablet"),
    "iPad Air 11-inch M4": ("https://www.apple.com/newsroom/images/2026/03/apple-introduces-the-new-ipad-air-powered-by-m4/article/Apple-iPad-Air-M4-Final-Cut-Pro-260302_big.jpg.large.jpg", "https://www.apple.com/newsroom/2026/03/apple-introduces-the-new-ipad-air-powered-by-m4/"),
    "AirPods 5": ("https://www.apple.com/newsroom/images/2026/09/apple-introduces-airpods-5-with-best-in-class-open-ear-active-noise-cancellation/article/Apple-AirPods-5-hero-260909_big.jpg.large.jpg", "https://www.apple.com/newsroom/2026/09/apple-introduces-airpods-5-with-best-in-class-open-ear-active-noise-cancellation/"),
    "Apple Watch Series 12": ("https://www.apple.com/newsroom/images/2026/09/introducing-apple-watch-series-12-with-the-all-new-health-sensing-system/article/Apple-Watch-Series-12-2up-260909_big.jpg.large.jpg", "https://www.apple.com/newsroom/2026/09/introducing-apple-watch-series-12-with-the-all-new-health-sensing-system/"),
    "MacBook Pro 14-inch M5 Pro": (None, "https://www.apple.com/newsroom/2026/03/apple-introduces-macbook-pro-with-all-new-m5-pro-and-m5-max/"),
    "MacBook Neo 13-inch": (None, "https://www.apple.com/newsroom/2026/03/say-hello-to-macbook-neo/"),
    "Pixel 11 Pro XL": (None, "https://store.google.com/us/product/pixel_11_pro_specs?hl=en-US"),
    "Galaxy A57 5G": (None, "https://news.samsung.com/global/samsung-unveils-galaxy-a57-5g-and-galaxy-a37-5g-packing-pro-level-features-at-awesome-price"),
    "Galaxy A37 5G": (None, "https://news.samsung.com/global/samsung-unveils-galaxy-a57-5g-and-galaxy-a37-5g-packing-pro-level-features-at-awesome-price"),
    "iPhone 17e": (None, "https://www.apple.com/newsroom/2026/03/macbook-neo-iphone-17e-ipad-air-with-m4-and-more-are-now-available/"),
    "WH-1000XM6": (None, "https://www.sony.com.hk/press/pdf/20250516_e.pdf"),
    "QuietComfort Ultra Headphones 2nd Gen": (None, "https://support.bose.com/article/product-specifications-bose-quietcomfort-ultra-headphones-2nd-gen?language=en_US"),
}


def seed(refresh_metadata: bool = False) -> int:
    with SessionLocal.begin() as db:
        categories = {row.name: row for row in db.scalars(select(Category)).all()}
        for name, description in CATEGORIES.items():
            category = categories.get(name)
            if category is None:
                category = Category(name=name, description=description)
                db.add(category)
            categories[name] = category
        db.flush()

        inserted = 0
        for category_name, name, brand, price, rating, stock, description, specs in _rows:
            product = db.scalar(select(Product).where(Product.name == name, Product.brand == brand))
            mapped_image, source_url = PRODUCT_MEDIA.get(name, (None, None))
            image_url = mapped_image or IMAGE_BY_CATEGORY[category_name]
            image_alt = (
                name if name.casefold().startswith(brand.casefold()) else f"{brand} {name}"
            ) if mapped_image else f"Generic {category_name.lower()} catalog image; product photo unavailable"
            values = {
                "description": description,
                "category_id": categories[category_name].id,
                "brand": brand,
                "price": Decimal(price),
                "image_url": image_url,
                "image_alt": image_alt,
                "source_url": source_url,
                "rating": rating,
                "stock": stock,
                "specifications": specs,
            }
            if product is None:
                db.add(Product(name=name, **values))
                inserted += 1
            elif refresh_metadata:
                # Explicitly scoped update: keep user/catalog-maintained price,
                # stock, rating, description, category, and specifications intact.
                product.image_alt = image_alt
            if product is not None and refresh_metadata and name in PRODUCT_MEDIA:
                _, source_url = PRODUCT_MEDIA[name]
                if mapped_image:
                    product.image_url = mapped_image
                product.source_url = source_url
    print(f"Catalog ready: {len(_rows)} demo products ({inserted} inserted this run).")
    return len(_rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-metadata", action="store_true", help="Update only official image/source metadata for mapped products")
    seed(refresh_metadata=parser.parse_args().refresh_metadata)
