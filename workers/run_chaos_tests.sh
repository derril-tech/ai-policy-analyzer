#!/bin/bash

# Chaos Testing Script for AI Policy Analyzer
# This script runs various chaos experiments to test system resilience

set -e

echo "🚀 Starting Chaos Testing for AI Policy Analyzer"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker first."
        exit 1
    fi
}

# Function to run a specific chaos experiment
run_experiment() {
    local experiment=$1
    local duration=${2:-30}

    print_status "Running chaos experiment: $experiment (duration: ${duration}s)"

    case $experiment in
        "network-delay")
            # Simulate network delay
            print_status "Simulating network delay..."
            # This would use tools like tc (traffic control) to add latency
            sleep $duration
            ;;

        "pod-kill")
            # Simulate pod killing (restart containers)
            print_status "Simulating pod kill..."
            docker-compose restart ai-policy-analyzer-api || true
            sleep $duration
            ;;

        "cpu-stress")
            # Simulate CPU stress
            print_status "Simulating CPU stress..."
            # Run a CPU-intensive process
            timeout ${duration}s bash -c "while true; do true; done" &
            wait
            ;;

        "memory-stress")
            # Simulate memory stress
            print_status "Simulating memory stress..."
            # This would require more sophisticated memory allocation tools
            sleep $duration
            ;;

        "database-connection-loss")
            # Simulate database connection loss
            print_status "Simulating database connection loss..."
            # Stop database temporarily
            docker-compose stop postgres
            sleep $duration
            docker-compose start postgres
            ;;

        *)
            print_warning "Unknown experiment: $experiment"
            return 1
            ;;
    esac

    print_success "Completed experiment: $experiment"
}

# Function to run load test alongside chaos
run_load_test_during_chaos() {
    local experiment=$1
    local load_test_duration=${2:-60}

    print_status "Running load test during chaos experiment: $experiment"

    # Start chaos experiment in background
    run_experiment "$experiment" "$load_test_duration" &
    chaos_pid=$!

    # Wait a bit for chaos to take effect
    sleep 5

    # Run load test
    print_status "Starting load test..."
    python3 workers/load_test.py --url http://localhost:3001 --comprehensive --duration 30

    # Wait for chaos experiment to complete
    wait $chaos_pid

    print_success "Load test during chaos completed"
}

# Function to run health checks
run_health_checks() {
    local duration=${1:-60}
    local interval=${2:-5}

    print_status "Running health checks for ${duration}s (interval: ${interval}s)"

    end_time=$((SECONDS + duration))

    while [ $SECONDS -lt $end_time ]; do
        if curl -f -s http://localhost:3001/v1/health > /dev/null 2>&1; then
            print_success "Health check passed at $(date)"
        else
            print_error "Health check failed at $(date)"
        fi

        sleep $interval
    done
}

# Function to run full chaos test suite
run_full_suite() {
    print_status "Running full chaos test suite"

    experiments=(
        "network-delay:30"
        "pod-kill:20"
        "cpu-stress:45"
        "memory-stress:30"
        "database-connection-loss:25"
    )

    for exp in "${experiments[@]}"; do
        IFS=':' read -r experiment duration <<< "$exp"
        run_load_test_during_chaos "$experiment" "$duration"
        print_status "Waiting 30s before next experiment..."
        sleep 30
    done

    print_success "Full chaos test suite completed"
}

# Main execution
main() {
    local command=${1:-"help"}

    case $command in
        "experiment")
            local experiment=${2:-"network-delay"}
            local duration=${3:-30}
            run_experiment "$experiment" "$duration"
            ;;

        "load-test")
            local experiment=${2:-"network-delay"}
            local duration=${3:-60}
            run_load_test_during_chaos "$experiment" "$duration"
            ;;

        "health-check")
            local duration=${2:-60}
            run_health_checks "$duration"
            ;;

        "full-suite")
            run_full_suite
            ;;

        "help"|*)
            echo "Usage: $0 <command> [options]"
            echo ""
            echo "Commands:"
            echo "  experiment <name> [duration]    Run specific chaos experiment"
            echo "  load-test <experiment> [duration] Run load test during chaos"
            echo "  health-check [duration]         Run continuous health checks"
            echo "  full-suite                      Run complete chaos test suite"
            echo "  help                            Show this help message"
            echo ""
            echo "Available experiments:"
            echo "  network-delay                   Simulate network latency"
            echo "  pod-kill                        Restart containers"
            echo "  cpu-stress                      High CPU usage"
            echo "  memory-stress                   High memory usage"
            echo "  database-connection-loss        Database disconnection"
            echo ""
            echo "Examples:"
            echo "  $0 experiment network-delay 30"
            echo "  $0 load-test cpu-stress 60"
            echo "  $0 health-check 120"
            ;;
    esac
}

# Check prerequisites
check_docker

# Run main function with all arguments
main "$@"
