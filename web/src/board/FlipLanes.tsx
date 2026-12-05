import { Component, createRef, type ReactNode, type RefObject } from 'react'

import { Flip } from '../motion'

type Props = {
  /** Which card sits where; a change means a card moved lane or appeared. */
  layoutKey: string
  /** Receives the old positions, for the board to animate from. */
  snapshot: RefObject<Flip.FlipState | null>
  className: string
  children: ReactNode
}

/**
 * Flip needs every card's position *before* React moves anything. A class
 * component is the one place React offers that moment:
 * getSnapshotBeforeUpdate runs after render but before the DOM changes.
 */
export class FlipLanes extends Component<Props> {
  private container = createRef<HTMLDivElement>()

  getSnapshotBeforeUpdate(previous: Props): Flip.FlipState | null {
    if (previous.layoutKey === this.props.layoutKey) return null
    const cards = this.container.current?.querySelectorAll('[data-flip-id]')
    return cards?.length ? Flip.getState(cards) : null
  }

  componentDidUpdate(_previous: Props, _state: unknown, snapshot: Flip.FlipState | null) {
    // Runs before the parent's layout effects, which play the animation.
    if (snapshot) this.props.snapshot.current = snapshot
  }

  render() {
    return (
      <div ref={this.container} className={this.props.className}>
        {this.props.children}
      </div>
    )
  }
}
