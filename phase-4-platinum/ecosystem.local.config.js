module.exports = {
  apps: [
    {
      name: "watchdog-local",
      script: ".venv/bin/python",
      args: "-m orchestrator.watchdog_loop",
      interpreter: "none",
      cwd: __dirname,
      env_file: ".env",
      restart_delay: 5000,
      autorestart: true,
      max_restarts: 10,
      min_uptime: "10s",
      log_file: "logs/watchdog-local.log",
      error_file: "logs/watchdog-local-error.log",
      time: true,
    },
  ],
};
