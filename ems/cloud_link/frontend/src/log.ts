type Logger = typeof console
export const logger: Logger | null = import.meta.env.MODE == 'development' ? console : null
