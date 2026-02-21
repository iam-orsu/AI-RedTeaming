#!/bin/bash

# FuckAI Lab Environment Controller
# Usage: ./run.sh [start|stop|clear]

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

case "$1" in
    start)
        echo -e "${GREEN}[*] Starting FuckAI Lab Environment...${NC}"
        docker-compose up --build -d
        echo -e "${GREEN}[+] Lab running at http://localhost:8000${NC}"
        ;;
    stop)
        echo -e "${YELLOW}[*] Stopping FuckAI Lab Environment...${NC}"
        docker-compose down
        echo -e "${YELLOW}[-] Lab stopped.${NC}"
        ;;
    clear)
        echo -e "${RED}[!] Destroying FuckAI Lab Environment (volumes + images)...${NC}"
        docker-compose down -v
        docker system prune -f
        echo -e "${RED}[x] Lab destroyed. All data wiped.${NC}"
        ;;
    *)
        echo "Usage: ./run.sh [start|stop|clear]"
        echo ""
        echo "  start  - Build and start the lab (docker-compose up --build -d)"
        echo "  stop   - Stop the lab (docker-compose down)"
        echo "  clear  - Destroy everything: containers, volumes, dangling images"
        exit 1
        ;;
esac
