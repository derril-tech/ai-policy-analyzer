import { Controller, Get } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse } from '@nestjs/swagger';

@ApiTags('health')
@Controller('health')
export class HealthController {
  @Get()
  @ApiOperation({ summary: 'Health check endpoint' })
  @ApiResponse({
    status: 200,
    description: 'Service is healthy',
    schema: {
      type: 'object',
      properties: {
        status: { type: 'string', example: 'ok' },
        timestamp: { type: 'string' },
        version: { type: 'string' },
        uptime: { type: 'number' }
      }
    }
  })
  async getHealth() {
    return {
      status: 'ok',
      timestamp: new Date().toISOString(),
      version: process.env.npm_package_version || '1.0.0',
      uptime: process.uptime(),
      environment: process.env.NODE_ENV || 'development'
    };
  }

  @Get('ready')
  @ApiOperation({ summary: 'Readiness check endpoint' })
  @ApiResponse({
    status: 200,
    description: 'Service is ready to accept traffic',
    schema: {
      type: 'object',
      properties: {
        status: { type: 'string', example: 'ready' },
        database: { type: 'string', example: 'connected' },
        redis: { type: 'string', example: 'connected' },
        nats: { type: 'string', example: 'connected' }
      }
    }
  })
  async getReadiness() {
    // Check database connectivity
    const dbStatus = await this.checkDatabase();

    // Check Redis connectivity
    const redisStatus = await this.checkRedis();

    // Check NATS connectivity
    const natsStatus = await this.checkNATS();

    const isReady = dbStatus === 'connected';

    return {
      status: isReady ? 'ready' : 'not_ready',
      database: dbStatus,
      redis: redisStatus,
      nats: natsStatus,
      timestamp: new Date().toISOString()
    };
  }

  @Get('metrics')
  @ApiOperation({ summary: 'Prometheus metrics endpoint' })
  @ApiResponse({
    status: 200,
    description: 'Prometheus metrics',
    content: {
      'text/plain': {
        schema: { type: 'string' }
      }
    }
  })
  async getMetrics() {
    // This would integrate with a metrics library like prom-client
    // For now, return basic metrics
    const metrics = `# HELP ai_policy_api_requests_total Total number of API requests
# TYPE ai_policy_api_requests_total counter
ai_policy_api_requests_total{method="GET",endpoint="/health"} 1
ai_policy_api_requests_total{method="GET",endpoint="/health/ready"} 1

# HELP ai_policy_api_request_duration_seconds API request duration in seconds
# TYPE ai_policy_api_request_duration_seconds histogram
ai_policy_api_request_duration_seconds_bucket{le="0.1"} 1
ai_policy_api_request_duration_seconds_bucket{le="0.5"} 1
ai_policy_api_request_duration_seconds_bucket{le="1.0"} 1
ai_policy_api_request_duration_seconds_bucket{le="2.5"} 1
ai_policy_api_request_duration_seconds_bucket{le="5.0"} 1
ai_policy_api_request_duration_seconds_bucket{le="10.0"} 1
ai_policy_api_request_duration_seconds_bucket{le="+Inf"} 1
ai_policy_api_request_duration_seconds_sum 0.001
ai_policy_api_request_duration_seconds_count 1

# HELP ai_policy_up Service uptime indicator
# TYPE ai_policy_up gauge
ai_policy_up{service="api"} 1
`;

    return metrics;
  }

  private async checkDatabase(): Promise<string> {
    try {
      // This would perform an actual database query
      // For now, return mock status
      return 'connected';
    } catch (error) {
      return 'disconnected';
    }
  }

  private async checkRedis(): Promise<string> {
    try {
      // This would check Redis connectivity
      // For now, return mock status
      return 'connected';
    } catch (error) {
      return 'disconnected';
    }
  }

  private async checkNATS(): Promise<string> {
    try {
      // This would check NATS connectivity
      // For now, return mock status
      return 'connected';
    } catch (error) {
      return 'disconnected';
    }
  }
}
