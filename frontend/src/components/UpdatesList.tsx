import { CalendarDays, Palette, SlidersHorizontal } from "lucide-react";
import styles from "../styles/UpdateList.module.css";

const ideas = [
  {
    title: "New skins",
    icon: Palette,
    items: [
      ["Garden", "Grow a seed into a towering redwood."],
      ["Space", "Merge space dust into moons, planets and stars."],
      ["Bakery", "Turn grains of wheat into a wedding cake."],
    ],
  },
  {
    title: "New mods",
    icon: SlidersHorizontal,
    items: [
      ["Preview", "See whether the next tile will be a 2 or a 4."],
      ["Skip Spawn", "Once per game, make a move without adding a new tile."],
      ["Sprint", "Earn the highest score you can in 100 moves."],
    ],
  },
  {
    title: "Challenges",
    icon: CalendarDays,
    items: [
      ["Daily board", "Try the same starting board as everyone else each day."],
      ["Rematch", "Replay a starting board and try a different opening."],
    ],
  },
];

export default function UpdateList() {
  return (
    <div className={styles.updates}>
      <p>Ideas for future updates</p>
      {ideas.map(({ title, icon: Icon, items }) => (
        <section key={title}>
          <h3><Icon aria-hidden="true" />{title}</h3>
          <ul>
            {items.map(([name, description]) => (
              <li key={name}><strong>{name}</strong> {description}</li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
