"""Editorial prompts for the supported methods. Never expose the author's draft hint to students."""

PROMPTS = (
    "Convert the travel time to minutes. A change in speed affects only the driving part of the journey.",
    "Add the speeds to measure how quickly the gap closes. Both vehicles travel for the same time.",
    "Take the same distance on each leg and add the times before forming a rate.",
    "Find the lead at the instant the second vehicle starts. Which speed measures how fast that lead disappears?",
    "Give each leg half the unknown distance. Include the entire halt when writing total elapsed time.",
    "Draw both arrivals on either side of the deadline. How much time does the higher speed save over the full route?",
    "Separate the mass of sugar from the rest of the batch. Which of the two masses increases?",
    "Find the value of a single ratio part from the total before looking at the requested quantity.",
    "Water changes the mass of the solution while the mass of salt stays fixed.",
    "Imagine first using only the weaker batch. How much more sugar does each kilogram of the stronger batch supply in its place?",
    "Each draw removes the same fraction of the ingredient still present. Track the amount after the first refill.",
    "Use the fraction retained after one draw to link the initial and final concentrations.",
    "Identify the marked price and the remaining fraction. Check whether the question asks for spending or saving.",
    "Write the selling price as a multiple of cost. The profit is a fraction of the cost.",
    "Apply the second discount to the price after the first discount. Track the fraction left at each stage.",
    "Compare new and old revenue on an initial base of 100. Multiply the price factor by the volume factor.",
    "Work backwards from each selling price separately. Each percentage is measured against that item's cost.",
    "Start with the required net receipt. Divide by the fraction kept after commission to find the buyer's payment, then undo the discount.",
)
