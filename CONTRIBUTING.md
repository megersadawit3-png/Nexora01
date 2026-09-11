# Contributing to Nexora

Thank you for your interest in contributing to Nexora Enterprise Operating Platform.

## Getting Started

1. Fork the repository
2. Clone your fork
3. Create a feature branch
4. Make your changes
5. Run tests
6. Submit a pull request

## Development Setup

### Prerequisites

- Docker & Docker Compose
- Git

### Quick Start

```bash
# Clone the repository
git clone https://github.com/yourusername/Nexora01.git
cd Nexora01

# Start all services
make up

# Run migrations
make migrate

# Seed initial data
make seed
