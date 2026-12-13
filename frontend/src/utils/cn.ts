import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'outline' | 'danger'
export type ButtonSize = 'sm' | 'md' | 'lg'

export function buttonClassName(
  variant: ButtonVariant = 'primary',
  size: ButtonSize = 'md',
  className?: string,
) {
  const variantStyles: Record<ButtonVariant, string> = {
    primary:
      'bg-[var(--lv-accent)] text-white hover:brightness-110 shadow-sm border border-transparent',
    secondary:
      'bg-[var(--lv-surface-muted)] text-[var(--lv-ink)] hover:brightness-95 border border-[var(--lv-border)]',
    outline:
      'bg-transparent text-[var(--lv-ink)] border border-[var(--lv-border-strong)] hover:bg-[var(--lv-surface-muted)]',
    ghost:
      'bg-transparent text-[var(--lv-ink-muted)] hover:text-[var(--lv-ink)] hover:bg-[var(--lv-surface-muted)] border border-transparent',
    danger: 'bg-[var(--lv-danger)] text-white hover:brightness-110 border border-transparent',
  }

  const sizeStyles: Record<ButtonSize, string> = {
    sm: 'h-8 px-3 text-xs rounded-lg',
    md: 'h-10 px-4 text-sm rounded-xl',
    lg: 'h-11 px-5 text-sm rounded-xl',
  }

  return cn(
    'inline-flex items-center justify-center gap-2 font-medium transition-all duration-150 disabled:opacity-50 disabled:pointer-events-none cursor-pointer focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--lv-accent)]',
    variantStyles[variant],
    sizeStyles[size],
    className,
  )
}
