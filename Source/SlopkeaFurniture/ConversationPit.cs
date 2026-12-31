using System.Collections.Generic;
using RimWorld;
using UnityEngine;
using Verse;

namespace SlopkeaFurniture
{
    /// <summary>
    /// The SÄNKA conversation pit's wood and carpet. Each cell is printed as four
    /// quarters, and each quarter depends only on the two sides it touches (and, at
    /// an inside corner, on the cell between them), so any dragged shape joins up.
    /// The rules and names must match Source/Art/pit_layout.py and draw_pit.py.
    /// </summary>
    public static class PitArt
    {
        public const string Folder = "Things/Building/Furniture/Slopkea/Pit/";
        private const float Cell = 192f, Margin = 48f, Lap = 2f;    // draw_pit.py: CELL, MARGIN, LAP
        private const int MaxRun = 200;
        private static readonly string[] Quarters = { "NW", "NE", "SE", "SW" };

        public static bool IsPit(Map map, IntVec3 c) => At<Building_SlopkeaPit>(map, c) != null || Seat(map, c) != null;

        public static Building_SlopkeaPitSeat Seat(Map map, IntVec3 c) => At<Building_SlopkeaPitSeat>(map, c);

        private static T At<T>(Map map, IntVec3 c) where T : Thing
        {
            if (!c.InBounds(map)) return null;
            List<Thing> things = map.thingGrid.ThingsListAtFast(c);
            for (int i = 0; i < things.Count; i++)
            {
                if (things[i] is T t) return t;
            }
            return null;
        }

        /// <summary>
        /// An open edge with a seat somewhere along it is a way into the pit, so it
        /// gets steps; an edge with none (a notch, or a pit with no seats) is only framed.
        /// </summary>
        private static bool HasSteps(Map map, IntVec3 c, Rot4 side)
        {
            for (int way = 0; way < 2; way++)
            {
                IntVec3 along = side.Rotated(way == 0 ? RotationDirection.Clockwise : RotationDirection.Counterclockwise).FacingCell;
                IntVec3 p = c;
                for (int i = 0; i < MaxRun && IsPit(map, p) && !IsPit(map, p + side.FacingCell); i++)
                {
                    if (Seat(map, p) != null) return true;
                    p += along;
                }
            }
            return false;
        }

        /// <summary>J joined, L a seat's ledge, T thin frame, S steps.</summary>
        private static char FloorSide(Map map, IntVec3 c, Rot4 side)
        {
            IntVec3 n = c + side.FacingCell;
            if (!IsPit(map, n)) return HasSteps(map, c, side) ? 'S' : 'T';
            Building_SlopkeaPitSeat seat = Seat(map, n);
            if (seat == null) return 'J';
            // A seat facing north with its back to the pit's edge hides its own ledge.
            bool hidden = side == Rot4.South && seat.Rotation == Rot4.North && !IsPit(map, n + IntVec3.South);
            return hidden ? 'J' : 'L';
        }

        /// <summary>O open (raised frame), J another seat, F the pit's floor.</summary>
        private static char SeatSide(Map map, IntVec3 c, Rot4 side)
        {
            IntVec3 n = c + side.FacingCell;
            return !IsPit(map, n) ? 'O' : Seat(map, n) != null ? 'J' : 'F';
        }

        public static void PrintFloor(SectionLayer layer, Thing floor)
        {
            Map map = floor.Map;
            IntVec3 c = floor.Position;
            for (int q = 0; q < 4; q++)
            {
                Rot4 ns = q < 2 ? Rot4.North : Rot4.South, ew = q == 1 || q == 2 ? Rot4.East : Rot4.West;
                char a = FloorSide(map, c, ns), b = FloorSide(map, c, ew);
                string corner = "";
                if (a == 'J' && b == 'J' && Seat(map, c + ns.FacingCell) == null && Seat(map, c + ew.FacingCell) == null)
                {
                    char x = FloorSide(map, c + ew.FacingCell, ns), y = FloorSide(map, c + ns.FacingCell, ew);
                    if (x != 'J' && y != 'J' && (x == 'L') == (y == 'L'))
                    {
                        a = x;
                        b = y;
                        corner = "d";
                    }
                }
                PrintQuarter(layer, floor, q, "Slopkea_PitF_" + Quarters[q] + "_" + corner + a + b, ShaderDatabase.CutoutComplex, floor.DrawColor, 0f);
            }
        }

        /// <summary>The raised frame and platform a seat stands on.</summary>
        public static void PrintSeatBase(SectionLayer layer, Thing seat)
        {
            Map map = seat.Map;
            IntVec3 c = seat.Position;
            for (int q = 0; q < 4; q++)
            {
                Rot4 ns = q < 2 ? Rot4.North : Rot4.South, ew = q == 1 || q == 2 ? Rot4.East : Rot4.West;
                char a = SeatSide(map, c, ns), b = SeatSide(map, c, ew);
                string corner = "";
                if (a != 'O' && b != 'O' && !IsPit(map, c + ns.FacingCell + ew.FacingCell))
                {
                    a = b = 'O';
                    corner = "d";
                }
                PrintQuarter(layer, seat, q, "Slopkea_PitB_" + Quarters[q] + "_" + corner + a + b, ShaderDatabase.Cutout, Color.white, 0.01f);
            }
        }

        private static void PrintQuarter(SectionLayer layer, Thing thing, int q, string name, Shader shader, Color colour, float lift)
        {
            // A quarter reaches Margin outside its cell and Lap past the middle.
            const float size = (Cell / 2f + Margin + Lap) / Cell;
            const float off = 0.5f + Margin / Cell - size / 2f;
            Graphic g = GraphicDatabase.Get<Graphic_Single>(Folder + name, shader, Vector2.one, colour);
            Vector3 center = thing.Position.ToVector3Shifted();
            center.x += q == 1 || q == 2 ? off : -off;
            center.z += q < 2 ? off : -off;
            center.y = AltitudeLayer.FloorEmplacement.AltitudeFor() + lift;
            Printer_Plane.PrintPlane(layer, center, new Vector2(size, size), g.MatSingle);
        }

        /// <summary>
        /// Steps and frames depend on seats further along the edge, so a change
        /// re-prints the whole pit it touches.
        /// </summary>
        public static void Dirty(Map map, IntVec3 at)
        {
            if (map == null) return;
            HashSet<IntVec3> seen = new HashSet<IntVec3> { at };
            Queue<IntVec3> open = new Queue<IntVec3>();
            open.Enqueue(at);
            while (open.Count > 0 && seen.Count < 2000)
            {
                IntVec3 c = open.Dequeue();
                map.mapDrawer.MapMeshDirty(c, MapMeshFlagDefOf.Things);
                for (int i = 0; i < 8; i++)
                {
                    IntVec3 n = c + GenAdj.AdjacentCells[i];
                    if (n.InBounds(map) && IsPit(map, n) && seen.Add(n)) open.Enqueue(n);
                }
            }
        }
    }

    /// <summary>
    /// SÄNKA conversation pit floor: dragged out in any shape. Not an edifice, so a
    /// coffee table or the pit seats stand on it. Under a seat, the seat draws the wood.
    /// </summary>
    public class Building_SlopkeaPit : Building
    {
        public override void SpawnSetup(Map map, bool respawningAfterLoad)
        {
            base.SpawnSetup(map, respawningAfterLoad);
            if (!respawningAfterLoad) PitArt.Dirty(map, Position);
        }

        public override void DeSpawn(DestroyMode mode = DestroyMode.Vanish)
        {
            Map map = Map;
            IntVec3 pos = Position;
            base.DeSpawn(mode);
            PitArt.Dirty(map, pos);
        }

        public override void Print(SectionLayer layer)
        {
            if (PitArt.Seat(Map, Position) == null) PitArt.PrintFloor(layer, this);
        }
    }

    /// <summary>
    /// SÄNKA pit seat: built-in seating run round the inside of the pit. Joins
    /// exactly like the sectional (runs, wrapped corners, back to back); only the
    /// cushions take the stuff, over the pit's own wood.
    /// </summary>
    public class Building_SlopkeaPitSeat : Building_SlopkeaSectional
    {
        // Must match Source/Art/draw_pit.py (pitseat_path).
        protected override string TexPrefix => PitArt.Folder + "Slopkea_PitSeat_";

        public override void SpawnSetup(Map map, bool respawningAfterLoad)
        {
            base.SpawnSetup(map, respawningAfterLoad);
            if (!respawningAfterLoad) PitArt.Dirty(map, Position);
        }

        public override void DeSpawn(DestroyMode mode = DestroyMode.Vanish)
        {
            Map map = Map;
            IntVec3 pos = Position;
            base.DeSpawn(mode);
            PitArt.Dirty(map, pos);
        }

        public override void Print(SectionLayer layer)
        {
            PitArt.PrintSeatBase(layer, this);
            base.Print(layer);
        }
    }
}
