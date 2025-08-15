# Dot Game

## Overview

A browser-based incremental clicker game built with vanilla HTML5 Canvas, CSS, and JavaScript. Players click on dots to earn currency and energy, which can be spent on upgrades to improve damage, critical hit chance, accuracy, and energy recovery. The game features a progression system with experience points, levels, and various status bars for tracking player stats.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Pure Client-Side**: Built entirely with vanilla HTML, CSS, and JavaScript without any frameworks
- **Canvas-Based Rendering**: Uses HTML5 Canvas for game graphics and dot visualization
- **Pixel Art Aesthetic**: Implements retro gaming style with pixelated fonts and sharp borders
- **Real-Time Updates**: Game loop handles continuous updates to energy, combo decay, and visual elements

### Game State Management
- **In-Memory State**: All game data stored in JavaScript variables (dots, energy, XP, level, upgrades)
- **No Persistence**: Game state resets on page reload - no local storage or backend saving
- **Event-Driven**: User interactions trigger immediate state changes and UI updates

### UI Components
- **Status Display System**: Multiple progress bars for energy, XP, combo charge, and health
- **Upgrade Button Grid**: Organized upgrade buttons with cost display and validation
- **Target System**: Visual feedback elements for game interactions
- **Responsive Layout**: Flexbox-based layout centered on viewport

### Game Mechanics
- **Progressive Upgrades**: Exponential cost scaling for damage, critical chance, accuracy, and recovery time
- **Energy System**: Limited resource that regenerates over time, consumed by actions
- **Combo System**: Timed multiplier system with decay mechanics
- **Level Progression**: XP-based leveling with increasing thresholds

## External Dependencies

### Web Fonts
- **Google Fonts**: Press Start 2P font for retro gaming aesthetic
- **CDN Delivery**: Fonts loaded directly from Google's CDN

### Development Server
- **Python HTTP Server**: Simple static file server for local development and deployment
- **Port Configuration**: Uses PORT environment variable (8000 for dev, dynamic for deployment)
- **Deployment Ready**: Configured for Replit Cloud Run deployment
- **No Database**: Pure static file serving without backend logic

## Deployment Configuration

### Server Setup
- **server.py**: Main development server (port 8000)
- **run.py**: Production server optimized for deployment (port 8080 default)
- **Port Handling**: Automatically detects PORT environment variable for deployment
- **Health Check Ready**: Proper request handling for deployment health checks

### Deployment Fixes Applied
- **Port Configuration**: Fixed port mapping for Replit Autoscale (external port 80)
- **Server Optimization**: Added proper request handling and health check responses
- **Environment Detection**: Automatic port selection based on deployment environment

### Browser APIs
- **Canvas 2D Context**: For game graphics rendering
- **DOM Manipulation**: Direct element access and event handling
- **Timer Functions**: setTimeout/setInterval for game loops and animations