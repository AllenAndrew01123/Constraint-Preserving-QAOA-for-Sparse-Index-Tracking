# Talk script

About 9:45 at a normal speaking pace. **[CLICK]** means press the key to show the next part. Indented "If asked" lines are only for questions, so don't read them out.

The same text is in the deck's speaker notes: `build_deck.py` copies it from this file.

## Slide 1: Intro (0:25, done by 0:25)

Hi everyone, I'm Allen. If you've ever looked into investing, you've probably heard the advice: just buy the index. My project starts from a simple question. Instead of buying all 100 stocks in the S&P 100, can we get almost the same result with only a few? And can a quantum algorithm, called QAOA, help us choose them?

## Slide 2: The problem (1:05, done by 1:30)

The S&P 100 is a list of 100 large US companies. If you want your money to move the way that list moves, the simple way is to buy all 100. But that's a lot to buy, and a lot to manage. So the goal is to pick a small group that, together, moves almost exactly like the full list. If the index goes up one percent, we want our few stocks to go up about one percent too.

My first problem was size. In QAOA, each stock needs its own qubit, and a normal computer can't simulate a hundred of those. So I scaled it down, which is what the animation shows. Start with all 100. Take a small random group, in blue. Then pick the best few, in gold. It goes through every combination I tested, up to 8 out of 16.

## Slide 3: Why not check everything? (0:50, done by 2:20)

The first idea anyone would have is: why not just check every option? The trouble is that the number of options explodes. Say a computer checks one million portfolios every second, and we want to pick a quarter of the stocks. With 20 stocks, it's done instantly. With 60, it takes almost two years. With all 100, almost eight billion years.

**[CLICK]** My test problems are small enough to check everything, so I used that to confirm my answers. But at the real size, it's too slow. Classical methods for this already exist. What I wanted to know is whether QAOA can do it too, and how it compares.

## Slide 4: Penalty QAOA: the idea (1:10, done by 3:30)

To use QAOA, I first had to turn this into math. So every portfolio gets a score, where lower is better. The blue part is how far the portfolio drifts from the index. The gray part is a small cost for replacing stocks we already own.

But there's a catch. We want exactly k stocks, let's say three, and that score doesn't know the rule. So the first approach, from class, is to add a fine, in red. Look at the example. Pick three, and there's no fine. Pick two, so you're off by one, and you pay lambda. Pick five, so you're off by two, and you pay four times that.

The tricky part is choosing lambda. Too small, and the algorithm ignores the rule. Too big, and the fine is all it cares about. So I tried ten different values on practice problems, and kept the one that worked best.

> If asked "why not use a bigger fine?": I tested it. A fine big enough to guarantee the rule gave more valid tries, but it found the best portfolio less often, because the fine drowns out the real score.

## Slide 5: Penalty QAOA: how it runs (0:55, done by 4:25)

Now we run QAOA on that score, in three steps. Start with every possible portfolio at once, all equally likely. Next, mark each one by its score. Then mix, by flipping stocks in and out, so that the good portfolios become more likely. We repeat mark and mix three times, and measure. That gives us one portfolio, and I call that one try.

Gamma and beta are how strongly we mark and how strongly we mix. We find them by training. Beta moves toward zero, so it mixes a lot early on, and then settles down.

But look at the chart. The rule here was three stocks, and only 21 percent of the tries actually picked three. The rest are wasted.

> If asked about the angles: each problem gets its own, and the slide shows the median over all 300. Gamma applies to the score after scaling it to a standard size, so it can be compared across problems.

## Slide 6: XY QAOA: the idea (0:40, done by 5:05)

So the natural next question is: what if the algorithm couldn't break the rule in the first place? That's the second approach, the XY mixer.

The trouble with the penalty version is that it flips one stock at a time. On the left, we have three stocks, one more gets flipped in, and now we have four. Rule broken.

XY swaps instead. On the right, whenever one stock comes in, another one goes out. So three always stays three. That means we don't need a fine at all, and there's no lambda to tune.

## Slide 7: XY QAOA: how it runs (0:50, done by 5:55)

The steps are the same: start, mark, mix. Only two things change. We start with only the portfolios that have exactly k stocks, which is called a Dicke state. And we mix by swapping.

Then I had to decide which stocks are allowed to swap, so I tested two versions. In the ring, each stock can only swap with its two neighbors. In complete, any stock can swap with any other. Complete has more freedom, but it needs a bigger circuit, so I wanted to see if it was worth it.

And because every move is a swap, 100 percent of the tries follow the rule. With the penalty, that was 21.

> If asked why the complete angles are so small: each stock can swap with every other one, so a little mixing goes a long way. The third layer is close to zero, so it often does very little. Better training might improve that.

## Slide 8: Setup (0:50, done by 6:45)

To test this, I used real daily stock prices. The main problem uses 2023 and 2024. 2022 only decides which stocks we already own at the start. And I kept 2025 aside as a final check. On that new data, the best portfolios still followed the index more closely than random ones.

I didn't want to rely on one lucky example, so I built 300 test problems: five group sizes, three amounts to pick, and 20 random groups for each. So one problem might be: here are 10 random stocks, find the best three.

Every method got the same 300 problems. And I did my tuning on separate practice problems, so I wasn't practicing on the test.

## Slide 9: Results (1:10, done by 7:55)

Here's how to read this. Each row is a method, and each column is a problem size. For example, under 10 stocks, the column marked 3 means pick 3 out of 10. Each number is the chance of finding the very best portfolio within 100 tries. Brighter is better.

The main thing is the red row against the two gold rows. XY beats the penalty in every single column. Overall, the complete version finds the best portfolio 83 percent of the time, against 47 for the penalty.

On the left, the problems are so small that even random guessing does well. The real difference shows up as they get bigger.

**[CLICK]** And on a single try, the complete version is about seven times more likely to find the best portfolio, mostly because it never wastes a try.

The bottom row, CPLEX, is a professional solver. It always finds the best one, so I used it as my answer key.

## Slide 10: Is quantum ahead? (1:00, done by 8:55)

So does that mean quantum wins? Not yet, for two reasons.

On the left, I gave every method more tries, up to 400. XY starts out ahead, but local search, a simple classical method, catches up and passes it. That's because local search learns as it goes, while XY's tries don't learn from each other. XY also needs training first, which isn't counted here. And CPLEX solved every one of these problems in under a second.

**[CLICK]** The second reason is on the right. Up to now, I assumed a perfect quantum computer. Real ones make small errors, and XY's circuits are longer, so it gets hurt more. I simulated that too. At the error rate of IBM's Kingston chip, XY is still ahead on this small problem. At about three times that, its lead is gone.

## Slide 11: Takeaway and future work (0:50, done by 9:45)

So what did I learn? How you handle the rule really matters. When we fined the algorithm for breaking it, most of its tries were wasted. When we built the rule in, no try was wasted, and it did much better. With 100 tries, it even beat the simple classical methods, although it needed training first. But overall, classical software is still the better choice today.

**[CLICK]** If I kept going, I'd do four things. Run it on a real quantum computer. Make the XY circuits smaller, so errors hurt less. Combine the changes that helped on their own. And try harder, more realistic problems.

Thank you. I'm happy to take any questions.
