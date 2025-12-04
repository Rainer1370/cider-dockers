define(['marionette',
    'collections/tests',
    'models/test',
    'views/testreport',
], function(Marionette,Tests, Test, TestReportView) {
       

    var TestItemView = Marionette.ItemView.extend({
        modelEvents: {
            change: 'render'
        },
        template: _.template('<a class="button rem r" href="#"><i class="fa fa-times"></i></a> <input type="radio" name="selected_file" value="<%-name%>" /> <%-name%> <br /> &nbsp; <%-date%>'),
        tagName: 'li',
        className: 'clearfix',

        ui: {
            sel: 'input[name=selected_file]'
        },

        events: {
            'click @ui.sel': 'selectFile',
            'click a.rem': 'destroyModel',
        },

        destroyModel: function(e) {
            e.preventDefault()
            this.model.set({ isSelected: false }).destroy()
        },

        onRender: function() {
            if (this.model.get('isSelected')) this.ui.sel.prop('checked', true)
        },

        selectFile: function(e) {
            this.model.set({ isSelected: true })
        }
    })


    var TestCollectionView = Marionette.CollectionView.extend({
        childView: TestItemView,
        tagName: 'ul',
    })


    return Marionette.LayoutView.extend({
        template: _.template('<h2><a href="#test">Report Viewer</a></h2><section class="config"><div class="dropfile"><i class="fa fa-2x fa-cloud-upload"></i> Drop File(s) Here<div class="progress"></div></div><div class="files"></div></section><section class="wrap"></section>'),

        regions: {
            rwrap: '.wrap',
            rfiles: '.files',
        },

        ui: {
            drop: '.dropfile',
        },

        events: {
            'dragover @ui.drop': 'dragHover',
            'dragleave @ui.drop': 'dragHover',
            'drop @ui.drop': 'uploadFile',
        },

        showReport: function(e) {
            var t = this.tests.findWhere({ isSelected: true })
            if (t) this.rwrap.show(new TestReportView({ model: t, local: true }))
            else this.rwrap.empty()
        },

        initialize: function(options) {
            this.tests = new Tests()
            this.listenTo(this.tests, 'selected:change', this.showReport)
        },

        onRender: function() {
            this.rfiles.show(new TestCollectionView({ collection: this.tests }))
        },


        dragHover: function(e) {
            e.stopPropagation()
            e.preventDefault()
            if (e.type == 'dragover') this.ui.drop.addClass('active')
            else this.ui.drop.removeClass('active')
        },

        uploadFile: function(e) {
            this.dragHover(e)
            var files = e.originalEvent.dataTransfer.files

            var deffs = []
            _.each(files, function(f,i) {
                app.status({ message: 'Loading '+f.name, timeout: 5000 })
                var t = new Test({ file: f })
                deffs.push(t.loaded)
                this.tests.add(t)
            }, this)


            $.when.apply($, deffs).then(this.loadLast.bind(this))
        },


        loadLast: function() {
            this.tests.last().set({ isSelected: true })
        }
    })

})