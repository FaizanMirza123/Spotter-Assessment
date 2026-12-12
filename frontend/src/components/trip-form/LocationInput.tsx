import { useId, useState, type ChangeEvent, type KeyboardEvent } from 'react'
import type { PlaceInput, PlaceSuggestion } from '../../api/types.ts'
import { useDebouncedValue } from '../../hooks/useDebouncedValue.ts'
import { useLocationSuggestions } from '../../hooks/useLocationSuggestions.ts'
import { PlaceIcon } from '../icons/Icons.tsx'
import styles from './LocationInput.module.css'

const DEBOUNCE_MS = 250

interface LocationInputProps {
  label: string
  placeholder: string
  value: PlaceInput | null
  onChange: (place: PlaceInput | null) => void
  error?: string
}

function splitLabel(label: string): [string, string] {
  const comma = label.indexOf(',')
  return comma === -1 ? [label, ''] : [label.slice(0, comma), label.slice(comma + 1).trim()]
}

export function LocationInput({ label, placeholder, value, onChange, error }: LocationInputProps) {
  const id = useId()
  const listId = `${id}-listbox`
  const errorId = `${id}-error`
  const [text, setText] = useState(value?.label ?? '')
  const [selectedLabel, setSelectedLabel] = useState<string | null>(value?.label ?? null)
  const [open, setOpen] = useState(false)
  const [activeIndex, setActiveIndex] = useState(-1)
  const debounced = useDebouncedValue(text, DEBOUNCE_MS)
  const query = value || debounced === selectedLabel ? '' : debounced
  const suggestions = useLocationSuggestions(query)
  const expanded = open && suggestions.length > 0
  const optionId = (index: number) => `${id}-option-${index}`

  function select(suggestion: PlaceSuggestion) {
    onChange({ label: suggestion.label, lat: suggestion.lat, lng: suggestion.lng })
    setText(suggestion.label)
    setSelectedLabel(suggestion.label)
    setOpen(false)
    setActiveIndex(-1)
  }

  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    setText(event.target.value)
    setOpen(true)
    setActiveIndex(-1)
    if (value) {
      onChange(null)
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setOpen(true)
      setActiveIndex((index) => Math.min(index + 1, suggestions.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActiveIndex((index) => Math.max(index - 1, 0))
    } else if (event.key === 'Enter' && expanded && activeIndex >= 0) {
      event.preventDefault()
      select(suggestions[activeIndex])
    } else if (event.key === 'Escape') {
      setOpen(false)
      setActiveIndex(-1)
    }
  }

  return (
    <div className={styles.field}>
      <label htmlFor={id} className="visually-hidden">
        {label}
      </label>
      <input
        id={id}
        className={styles.input}
        type="text"
        role="combobox"
        autoComplete="off"
        placeholder={placeholder}
        value={text}
        aria-expanded={expanded}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={expanded && activeIndex >= 0 ? optionId(activeIndex) : undefined}
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
      />
      <ul id={listId} role="listbox" aria-label={`${label} suggestions`} className={styles.listbox} hidden={!expanded}>
        {suggestions.map((suggestion, index) => {
          const [primary, secondary] = splitLabel(suggestion.label)
          return (
            <li
              key={suggestion.id}
              id={optionId(index)}
              role="option"
              aria-selected={index === activeIndex}
              className={styles.option}
              onMouseDown={(event) => {
                event.preventDefault()
                select(suggestion)
              }}
            >
              <PlaceIcon className={styles.optionIcon} />
              <span className={styles.optionText}>
                <span className={styles.primary}>{primary}</span>
                {secondary && <span className={styles.secondary}>{secondary}</span>}
              </span>
            </li>
          )
        })}
      </ul>
      {error && (
        <p id={errorId} className={styles.error}>
          {error}
        </p>
      )}
    </div>
  )
}
