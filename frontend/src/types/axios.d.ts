import 'axios'

declare module 'axios' {
  interface AxiosError<T = unknown, D = any> {
    displayMessage?: string
  }
}
