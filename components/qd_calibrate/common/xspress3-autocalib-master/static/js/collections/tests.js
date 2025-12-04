define(['backbone.paginator', 'models/test', 'utils/kvcollection'], function(PageableCollection, Test, KVCollection) {

    return PageableCollection.extend(_.extend({}, KVCollection, {
        url: '/test',

        model: Test,
        mode: 'client',

        keyAttribute: 'title',
        valueAttribute: 'name',
       
        state: {
            pageSize: 9999,
        },


        initialize: function() {
            this.on('change:isSelected', this.onSelectedChanged, this);
        },

        onSelectedChanged: function(model) {
            this.each(function(model) {
                if (model.get('isSelected') === true && !model._changing) {
                    model.set({isSelected: false})
                }
            })
            this.trigger('selected:change')
        }
    }))
  
})