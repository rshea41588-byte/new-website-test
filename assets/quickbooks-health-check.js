// The assessment runs entirely in memory. No answers go to a form, URL, storage or analytics.
(() => {
    'use strict';

    const unsure = ['I’m not sure', 'verify'];
    const questions = [
        {
            topic: 'Reconciliation',
            prompt: 'How up to date are your bank and credit card reconciliations?',
            hint: 'Think of your least up-to-date account. Downloading transactions is only the first step.',
            choices: [
                ['Reconciled through the latest statement', 'good'],
                ['One or two months behind', 'review'],
                ['Three or more months behind, or never reconciled', 'review',
                    'List the last reconciled date for each account. Collect statements from the first missing month forward. If you have never reconciled, confirm the starting balances before working through one month at a time.'],
                unsure
            ],
            action: 'Compare the date on each account’s last reconciliation report with the latest statement. Work forward from the oldest missing statement, one account and month at a time.',
            link: ['/Blog/how-to-reconcile-in-quickbooks-online', 'How to reconcile an account']
        },
        {
            topic: 'Balance differences',
            prompt: 'Have you seen a balance difference you couldn’t explain?',
            hint: 'Examples include a changed beginning balance or an adjustment made just to finish a reconciliation.',
            choices: [
                ['No, the balances check out', 'good'],
                ['Yes, there’s an unexplained difference or adjustment', 'review'],
                unsure
            ],
            action: 'Compare the prior reconciliation report with that month’s statement. Look for edited or deleted transactions and check the opening balance. Ask for help before changing a closed period or adding an adjustment.',
            link: ['/Blog/how-to-reconcile-in-quickbooks-online', 'Check the reconciliation process']
        },
        {
            topic: 'Bank transactions',
            prompt: 'How do you handle downloaded bank transactions?',
            hint: 'For example, a customer payment you already entered may also appear in the bank feed.',
            choices: [
                ['I check for a match before adding anything', 'good'],
                ['I usually add everything or rely on automatic rules', 'review'],
                ['I see duplicate or missing transactions', 'review',
                    'Pick a statement with a gap or duplicate. Compare the statement lines with the account register, including transfers between accounts. Check the original entries and their reconciliation status before removing anything.'],
                ['I enter transactions manually and check them against statements', 'good'],
                unsure
            ],
            action: 'Pick a recent statement and trace several deposits and transfers through the register. Look for entries recorded twice. Review bank rules and match existing transactions before adding new ones.',
            link: ['/Blog/bookkeeping-mistakes-small-business-orlando', 'Common bookkeeping mistakes']
        },
        {
            topic: 'Categories',
            prompt: 'What’s left to categorize in your last full month?',
            hint: 'Look for transactions waiting for review, uncategorized income or expenses, and items parked in “Ask My Accountant.”',
            choices: [
                ['Everything has been reviewed and categorized', 'good'],
                ['A few items still need an explanation', 'review'],
                ['There’s a backlog spanning several months', 'review',
                    'Work through uncategorized items one month at a time. Group recurring vendors together and confirm what each charge was for before applying a category to a batch.'],
                unsure
            ],
            action: 'Review the bank feed and run a transaction report for uncategorized items. Use receipts to identify what you bought. Keep a short list of questions for any items you can’t place.',
            link: ['/Blog/chart-of-accounts-quickbooks-online-orlando', 'Understand your chart of accounts']
        },
        {
            topic: 'Personal spending',
            prompt: 'Are personal purchases kept out of business expenses?',
            hint: 'Think about both personal charges on the company card and business purchases you paid for yourself.',
            choices: [
                ['Yes, I keep them separate or account for them separately', 'good'],
                ['Some personal and business charges are mixed together', 'review'],
                unsure
            ],
            action: 'Flag mixed purchases and keep the receipts. Separate the business portion and ask your bookkeeper how to record owner-paid costs or personal charges for your business structure.',
            link: ['/Blog/monthly-bookkeeping-checklist-orlando', 'Use a monthly bookkeeping checklist']
        },
        {
            topic: 'Customer deposits',
            prompt: 'Can you trace customer payments to the deposits in your bank?',
            hint: 'A payment processor may combine several sales, subtract fees and send a single deposit.',
            choices: [
                ['Yes, the payments, fees and payouts match', 'good'],
                ['Some deposits or older payments are unexplained', 'review'],
                unsure,
                ['I haven’t received customer payments yet', 'skip']
            ],
            action: 'Match one payout report to the bank deposit, including fees and refunds. Check older payments in Undeposited Funds against actual deposits. Some payments may still be in transit.',
            link: ['/Blog/undeposited-funds-quickbooks-online', 'Review Undeposited Funds']
        },
        {
            topic: 'Customer invoices',
            prompt: 'Does your open invoice list show what customers still owe?',
            hint: 'Look for paid invoices that still show as overdue, duplicate invoices or unexpected customer credits.',
            choices: [
                ['Yes, I’ve checked the open balances', 'good'],
                ['Some invoices or credits look wrong', 'review'],
                unsure,
                ['I don’t use customer invoices', 'skip']
            ],
            action: 'Compare the Accounts Receivable Aging Summary with recent customer payments. Trace the oldest questionable invoice to the payment and deposit before sending a reminder or writing it off.',
            link: ['/Blog/accounts-receivable-vs-accounts-payable-quickbooks', 'Review customer and vendor balances']
        },
        {
            topic: 'Vendor bills',
            prompt: 'Does the unpaid bills list match what you owe your vendors?',
            hint: 'For example, a bill can stay open if its payment was entered as a separate expense.',
            choices: [
                ['Yes, the amounts still due are accurate', 'good'],
                ['Some paid bills, duplicates or credits look wrong', 'review'],
                unsure,
                ['I don’t track unpaid bills in QuickBooks', 'skip']
            ],
            action: 'Compare the Accounts Payable Aging Summary with supplier statements. For a bill you already paid, check whether the bank payment was linked to that bill or entered as a second expense.',
            link: ['/Blog/accounts-receivable-vs-accounts-payable-quickbooks', 'Review customer and vendor balances']
        },
        {
            topic: 'Business loans',
            prompt: 'Do your loan balances agree with your lender statements?',
            hint: 'Compare principal balances on the same date. A payment can include principal, interest and fees.',
            choices: [
                ['Yes, I’ve matched the remaining principal', 'good'],
                ['The balances differ or I expense the entire payment', 'review'],
                unsure,
                ['My business has no loans', 'skip']
            ],
            action: 'Match each loan to a lender statement for the same date. Trace the principal, interest and fees on a recent payment to their separate entries. Have unexplained differences reviewed before changing older balances.',
            link: ['/Blog/quickbooks-profit-vs-bank-balance', 'See how loan payments affect cash and profit']
        },
        {
            topic: 'Monthly reports',
            prompt: 'When did you last review both key financial reports?',
            hint: 'The profit and loss report covers a period. The balance sheet shows what you own and owe on a particular date.',
            choices: [
                ['Last full month, and the figures made sense', 'good'],
                ['I checked, but some numbers look wrong', 'review',
                    'Open the detail behind the largest unexplained figure. Compare it with the prior month and trace the transactions to supporting records. Resolve any bank or payment issues above before relying on those totals.'],
                ['I rarely review both reports', 'review'],
                unsure
            ],
            action: 'Run a profit and loss report for the last full month and a balance sheet as of that month’s end. Compare both with the previous month and investigate unexpected balances or large changes.',
            link: ['/Blog/how-to-read-pl-balance-sheet-orlando', 'Read a profit and loss report and balance sheet']
        }
    ];

    const get = id => document.getElementById(id);
    const answers = [];
    const segments = questions.map(() => document.createElement('span'));
    document.querySelector('.track').append(...segments);
    let index = 0;
    let editing = false;

    function element(tag, text, className) {
        const node = document.createElement(tag);
        node.textContent = text;
        if (className) node.className = className;
        return node;
    }

    function focusAt(heading, section) {
        heading.focus({ preventScroll: true });
        const bounds = section.getBoundingClientRect();
        if (bounds.top < 0 || bounds.bottom > window.innerHeight) {
            section.scrollIntoView({ block: 'start' });
        }
    }

    function showQuestion(at, focus = true) {
        index = at;
        const q = questions[index];
        const last = index === questions.length - 1;
        get('assessment').hidden = false;
        get('results').hidden = true;
        get('topic').textContent = q.topic;
        get('step').textContent = `Question ${index + 1} of ${questions.length}`;
        segments.forEach((segment, i) => {
            segment.className = i === index ? 'current' : answers[i] ? 'done' : '';
        });
        get('prompt').textContent = q.prompt;
        get('hint').textContent = q.hint;
        const options = q.choices.map((choice, i) => {
            const input = document.createElement('input');
            input.type = 'radio';
            input.name = 'answer';
            input.autocomplete = 'off';
            input.value = String(i);
            input.checked = answers[index] === choice;
            const label = document.createElement('label');
            label.append(input, element('span', choice[0]));
            return label;
        });
        get('choices').replaceChildren(...options);
        get('previous').hidden = !index || editing;
        get('next').disabled = !answers[index];
        get('next').querySelector('span').textContent = editing ? 'Update results' : last ? 'See my results' : 'Continue';
        if (focus) focusAt(get('prompt'), get('quiz'));
    }

    // Keep confirmed issues ahead of things the owner is unsure about.
    // Within each group, resolve the underlying records before interpreting reports.
    function showResults() {
        const groups = { review: [], verify: [], good: [], skip: [] };
        const list = get('responses').querySelector('ol');
        list.replaceChildren();
        answers.forEach(([answer, status, specificAction], i) => {
            const q = questions[i];
            groups[status].push({ ...q, action: specificAction || q.action });
            const item = document.createElement('li');
            const line = element('div', q.topic);
            line.append(element('span', answer));
            const edit = element('button', 'Edit', 'plain');
            edit.type = 'button';
            edit.setAttribute('aria-label', 'Edit answer for ' + q.topic);
            edit.addEventListener('click', () => {
                editing = true;
                showQuestion(i);
            });
            item.append(line, edit);
            list.append(item);
        });
        editing = false;
        get('responses').open = false;
        const count = groups.review.length;
        const unknown = groups.verify.length;
        get('result-title').textContent = count ? 'What to review first' : unknown ? 'What to verify' : 'Your answers look on track';
        const first = groups.review[0] || groups.verify[0];
        let summary = 'You reported no concerns in the areas that apply to your business. Keep these checks in your monthly routine.';
        if (first) {
            summary = 'Start with ' + first.topic.toLowerCase() + '. ';
            if (count + unknown === 1) summary += 'Your other applicable checks look on track.';
            else if (count) summary += 'Work through the remaining items in order.';
            else summary += 'Check these items against your records to see if anything needs attention.';
        }
        get('summary').textContent = summary;

        const breakdown = get('breakdown');
        breakdown.replaceChildren();
        for (const [key, title] of Object.entries({ review: 'To review', verify: 'To verify', good: 'On track', skip: 'Not applicable' })) {
            if (key === 'skip' && !groups.skip.length) continue;
            const block = element('div', title, key);
            block.prepend(element('strong', groups[key].length));
            breakdown.append(block);
        }
        const tasks = get('recommendations');
        tasks.replaceChildren();
        for (const [key, title] of [['review', 'Review'], ['verify', 'Verify']]) {
            for (const q of groups[key]) {
                const task = document.createElement('section');
                const link = element('a', q.link[1] + ' →');
                link.href = q.link[0];
                task.append(element('span', title, 'status ' + key), element('h4', q.topic),
                    element('p', q.action), link);
                tasks.append(task);
            }
        }
        if (groups.good.length) {
            const maintenance = document.createElement('section');
            maintenance.append(element('span', 'On track', 'status good'), element('h4', 'Keep checking each month'),
                element('p', groups.good.map(q => q.topic).join(' · ')));
            if (!count && !unknown) {
                const guide = element('a', 'See the monthly bookkeeping checklist →');
                guide.href = '/Blog/monthly-bookkeeping-checklist-orlando';
                maintenance.append(element('p', 'As you finish each month, save the statements and reports you checked. Make a note of anything still outstanding and follow up when the next statement arrives.'), guide);
            }
            tasks.append(maintenance);
        }
        get('assessment').hidden = true;
        get('results').hidden = false;
        focusAt(get('result-title'), get('results'));
    }

    get('choices').addEventListener('change', () => { get('next').disabled = false; });
    get('previous').addEventListener('click', () => {
        const choice = get('choices').querySelector(':checked');
        if (choice) answers[index] = questions[index].choices[choice.value];
        showQuestion(index - 1);
    });
    get('next').addEventListener('click', () => {
        const choice = get('choices').querySelector(':checked');
        if (!choice) return;
        answers[index] = questions[index].choices[choice.value];
        if (editing || index === questions.length - 1) showResults();
        else showQuestion(index + 1);
    });
    get('print').addEventListener('click', () => window.print());
    get('reset').addEventListener('click', () => {
        answers.length = 0;
        get('recommendations').replaceChildren();
        get('responses').querySelector('ol').replaceChildren();
        get('breakdown').replaceChildren();
        get('summary').textContent = '';
        get('result-title').textContent = '';
        showQuestion(0);
    });
    showQuestion(0, false);
    get('manual').hidden = true;
    get('quiz').hidden = false;
})();
