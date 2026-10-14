/**
 * "Show me": any page can ask the app shell to open a page and light up one button or
 * menu item on it, the way the guided tour does. AppLayout provides it; Ask KHOJ and
 * the dashboard's journey tracker use it.
 */
import { createContext, useContext } from 'react';

export interface ShowMe {
  /** The `data-tour` value of the element to light up. */
  target: string;
  /** The page it is on, when that is not every page (menu items are). */
  path?: string;
  /** Already in the person's language. */
  title: string;
  body?: string;
  /** What asked for it, shown on the card: "Ask KHOJ", "Do this next". */
  label: string;
}

const GuideContext = createContext<(request: ShowMe) => void>(() => undefined);

export const GuideProvider = GuideContext.Provider;

export function useShowMe(): (request: ShowMe) => void {
  return useContext(GuideContext);
}
